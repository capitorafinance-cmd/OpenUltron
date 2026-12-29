package com.ultron.phone

import android.Manifest
import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ContentUris
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Color
import android.media.MediaMetadataRetriever
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.provider.OpenableColumns
import android.text.SpannableString
import android.text.Spanned
import android.text.style.AbsoluteSizeSpan
import android.text.style.BackgroundColorSpan
import android.text.style.ForegroundColorSpan
import android.text.style.StyleSpan
import android.util.Base64
import android.util.Log
import androidx.annotation.OptIn
import androidx.core.content.FileProvider
import androidx.media3.common.Effect
import androidx.media3.common.MediaItem
import androidx.media3.common.MimeTypes
import androidx.media3.common.util.UnstableApi
import androidx.media3.effect.OverlayEffect
import androidx.media3.effect.Presentation
import androidx.media3.effect.StaticOverlaySettings
import androidx.media3.effect.TextOverlay
import androidx.media3.transformer.Composition
import androidx.media3.transformer.EditedMediaItem
import androidx.media3.transformer.EditedMediaItemSequence
import androidx.media3.transformer.Effects
import androidx.media3.transformer.ExportException
import androidx.media3.transformer.ExportResult
import androidx.media3.transformer.ProgressHolder
import androidx.media3.transformer.Transformer
import app.tauri.annotation.ActivityCallback
import app.tauri.annotation.Command
import app.tauri.annotation.InvokeArg
import app.tauri.annotation.Permission
import app.tauri.annotation.PermissionCallback
import app.tauri.annotation.TauriPlugin
import app.tauri.plugin.Channel
import app.tauri.plugin.Invoke
import app.tauri.plugin.JSObject
import app.tauri.plugin.Plugin
import androidx.activity.result.ActivityResult
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors

@InvokeArg
class EditArgs {
    var from: Long = 0 // milliseconds
    var to: Long = 0 // 0: to the end
    var last: Long = 0 // keep only this much of the end
    var shape: String = "" // vertical (cut to 9:16), fit (9:16 with bars), square, wide, or as it is
    var mute: Boolean = false
    var words: String = "" // on top of the picture
    lateinit var onData: Channel
}

@InvokeArg
class ShareArgs {
    var app: String = "" // empty: Android asks which one
    var title: String = ""
    var text: String = ""
    var video: Boolean = true
}

@InvokeArg
class CopyArgs {
    var text: String = ""
}

/**
 * Videos on the phone (frontend/src/lib/creator.ts): pick one, cut it, make it vertical, write on it, and hand it to
 * another app. Editing happens on this phone, with Android's own encoder (AndroidX Media3); the original is never
 * changed. Nothing is ever published here: sharing opens the other app, and its last button is yours.
 */
@OptIn(UnstableApi::class)
@TauriPlugin(
    permissions = [
        Permission(strings = [Manifest.permission.READ_MEDIA_VIDEO], alias = "videos"),
        Permission(strings = [Manifest.permission.READ_EXTERNAL_STORAGE], alias = "storage"),
    ]
)
class CreatorPlugin(private val activity: Activity) : Plugin(activity) {
    private val work = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    @Volatile private var video: Uri? = null // the one you're working on
    private var export: Transformer? = null // main thread only
    private var giveUp: ((String) -> Unit)? = null
    private val halt: () -> Unit = { main.post { stop(Lockdown.SAID) } }

    init { Lockdown.onEngage(halt) }

    override fun onDestroy() { Lockdown.forget(halt); super.onDestroy() }

    private fun locked(invoke: Invoke): Boolean = Lockdown.active(activity).also { if (it) invoke.reject(Lockdown.SAID) }

    // ------------------------------------------------------------ choosing one
    /** Android's own picker: Ultron sees only the video you tap, and needs no permission. */
    @Command
    fun pick(invoke: Invoke) {
        if (locked(invoke)) return
        val intent = if (Build.VERSION.SDK_INT >= 33) Intent(MediaStore.ACTION_PICK_IMAGES).setType("video/*")
            else Intent(Intent.ACTION_GET_CONTENT).setType("video/*").addCategory(Intent.CATEGORY_OPENABLE)
        try { startActivityForResult(invoke, intent, "picked") } catch (_: Exception) { invoke.reject("This phone has no video picker.") }
    }

    @ActivityCallback
    private fun picked(invoke: Invoke, result: ActivityResult) {
        val uri = result.data?.data ?: return invoke.reject("You didn't pick a video.")
        use(invoke, uri)
    }

    /** "My last video": this one does need Android's permission to see your videos. */
    @Command
    fun latest(invoke: Invoke) {
        if (locked(invoke)) return
        val alias = if (Build.VERSION.SDK_INT >= 33) "videos" else "storage"
        if (getPermissionState(alias) != app.tauri.PermissionState.GRANTED) return requestPermissionForAlias(alias, invoke, "latestAnswered")
        newest(invoke)
    }

    @PermissionCallback
    private fun latestAnswered(invoke: Invoke) = newest(invoke) // Android 14 can allow a few videos only: then the newest of those

    private fun newest(invoke: Invoke) {
        work.execute {
            val found = try {
                val all = MediaStore.Video.Media.EXTERNAL_CONTENT_URI
                activity.contentResolver.query(all, arrayOf(MediaStore.Video.Media._ID), null, null, "${MediaStore.Video.Media.DATE_ADDED} DESC")?.use { q ->
                    if (q.moveToFirst()) ContentUris.withAppendedId(all, q.getLong(0)) else null
                }
            } catch (_: Exception) { null } // no permission
            if (found == null) invoke.reject("I can't see your videos. Say \"pick a video\" and tap the one you want.") else read(invoke, found)
        }
    }

    private fun use(invoke: Invoke, uri: Uri) = work.execute { read(invoke, uri) }

    /** Makes it the current video, and tells the HUD what it is. */
    private fun read(invoke: Invoke, uri: Uri) {
        try {
            val out = about(uri)
            video = uri
            invoke.resolve(out)
        } catch (e: Exception) {
            Log.w("Ultron", "Reading a video", e)
            invoke.reject("I couldn't open that video.")
        }
    }

    private class About(val ms: Long, val width: Int, val height: Int, val picture: String)

    private fun look(uri: Uri): About {
        val r = MediaMetadataRetriever()
        try {
            r.setDataSource(activity, uri)
            fun num(key: Int) = r.extractMetadata(key)?.toLongOrNull() ?: 0
            val turned = num(MediaMetadataRetriever.METADATA_KEY_VIDEO_ROTATION) % 180 != 0L
            val (w, h) = num(MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH).toInt() to num(MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT).toInt()
            val ms = num(MediaMetadataRetriever.METADATA_KEY_DURATION)
            if (w <= 0 || h <= 0 || ms <= 0) throw IOException("no video in it")
            val shot = r.getFrameAtTime(minOf(ms / 2, 1_000) * 1_000)?.let { b ->
                val small = 320.0 / maxOf(b.width, b.height)
                val out = ByteArrayOutputStream()
                Bitmap.createScaledBitmap(b, (b.width * small).toInt().coerceAtLeast(1), (b.height * small).toInt().coerceAtLeast(1), true).compress(Bitmap.CompressFormat.JPEG, 80, out)
                "data:image/jpeg;base64," + Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP)
            }
            return About(ms, if (turned) h else w, if (turned) w else h, shot ?: "")
        } finally {
            r.release()
        }
    }

    private fun name(uri: Uri): String = try {
        activity.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { if (it.moveToFirst()) it.getString(0) else null }
    } catch (_: Exception) { null } ?: "Video"

    private fun about(uri: Uri): JSObject {
        val a = look(uri)
        return JSObject().apply { put("name", name(uri)); put("ms", a.ms); put("width", a.width); put("height", a.height); put("picture", a.picture) }
    }

    // ----------------------------------------------------------------- editing
    /** Writes a new video next to the old one, and makes it the current video. */
    @Command
    fun edit(invoke: Invoke) {
        if (locked(invoke)) return
        val a = invoke.parseArgs(EditArgs::class.java)
        val from = video ?: return invoke.reject("Pick a video first.")
        work.execute {
            val part = File(activity.cacheDir, "creator/edit.mp4")
            try {
                val was = look(from)
                val (start, end) = CreatorRules.span(a.from, a.to, a.last, was.ms) ?: return@execute invoke.reject("That leaves nothing of the video. It is ${was.ms / 1000} seconds long.")
                part.parentFile?.mkdirs()
                part.delete()
                if (activity.cacheDir.usableSpace < 400_000_000) return@execute invoke.reject("Your phone is almost full. Free some space and try again.")
                main.post { start(invoke, a, from, was, start, end, part) }
            } catch (e: Exception) {
                Log.w("Ultron", "Editing a video", e)
                invoke.reject("I couldn't read that video.")
            }
        }
    }

    /** Main thread: Media3 wants everything about one export on the thread that began it. */
    private fun start(invoke: Invoke, a: EditArgs, from: Uri, was: About, begin: Long, end: Long, part: File) {
        if (export != null) return invoke.reject("I'm still working on the last edit. Say \"stop\" to cancel it.")
        if (locked(invoke)) return
        try {
            val item = MediaItem.Builder().setUri(from).apply {
                if (begin > 0 || end < was.ms) setClippingConfiguration(MediaItem.ClippingConfiguration.Builder().setStartPositionMs(begin).setEndPositionMs(end).build())
            }.build()
            val size = CreatorRules.frame(a.shape, was.width, was.height)
            val effects = ArrayList<Effect>()
            if (size != null) effects.add(Presentation.createForWidthAndHeight(size.first, size.second, if (a.shape == "fit") Presentation.LAYOUT_SCALE_TO_FIT else Presentation.LAYOUT_SCALE_TO_FIT_WITH_CROP))
            if (a.words.isNotBlank()) effects.add(written(a.words.take(120), size?.first ?: was.width))
            val edited = EditedMediaItem.Builder(item).setRemoveAudio(a.mute).setEffects(Effects(emptyList(), effects)).build()
            val whole = Composition.Builder(EditedMediaItemSequence.Builder(edited).build())
                // HDR recordings look grey in many apps, and this phone may not be able to write them.
                .apply { if (effects.isNotEmpty()) setHdrMode(Composition.HDR_MODE_TONE_MAP_HDR_TO_SDR_USING_OPEN_GL) }.build()
            var over = false
            fun finish(done: () -> Unit) { if (!over) { over = true; export = null; giveUp = null; done() } }
            giveUp = { why -> finish { part.delete(); invoke.reject(why) } }
            val t = Transformer.Builder(activity)
                .apply { if (effects.isNotEmpty()) setVideoMimeType(MimeTypes.VIDEO_H264) }
                .addListener(object : Transformer.Listener {
                    override fun onCompleted(composition: Composition, exportResult: ExportResult) = finish { work.execute { keep(invoke, part) } }
                    override fun onError(composition: Composition, exportResult: ExportResult, exportException: ExportException) = finish {
                        Log.w("Ultron", "Editing a video", exportException)
                        part.delete()
                        invoke.reject("This phone couldn't make that edit (${exportException.errorCodeName}). Try a shorter part.")
                    }
                })
                .build()
            export = t
            t.start(whole, part.path)
            val holder = ProgressHolder()
            main.post(object : Runnable {
                override fun run() {
                    if (export !== t) return
                    if (t.getProgress(holder) == Transformer.PROGRESS_STATE_AVAILABLE) a.onData.send(JSObject().apply { put("percent", holder.progress) })
                    main.postDelayed(this, 500)
                }
            })
        } catch (e: Exception) {
            Log.w("Ultron", "Editing a video", e)
            export = null
            giveUp = null
            invoke.reject("This phone couldn't make that edit.")
        }
    }

    private fun written(words: String, width: Int): OverlayEffect {
        val s = SpannableString(CreatorRules.wrap(words))
        fun set(what: Any) = s.setSpan(what, 0, s.length, Spanned.SPAN_INCLUSIVE_INCLUSIVE)
        set(AbsoluteSizeSpan((width / 13).coerceAtLeast(24)))
        set(ForegroundColorSpan(Color.WHITE))
        set(BackgroundColorSpan(Color.parseColor("#B3000000")))
        set(StyleSpan(android.graphics.Typeface.BOLD))
        val place = StaticOverlaySettings.Builder().setBackgroundFrameAnchor(0f, 0.55f).build() // the upper part: buttons cover the lower one in Reels and Shorts
        return OverlayEffect(listOf(TextOverlay.createStaticTextOverlay(s, place)))
    }

    /** The finished video goes to your gallery, under Movies/Ultron. */
    private fun keep(invoke: Invoke, part: File) {
        val called = "Ultron-${SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(Date())}.mp4"
        var saved: Uri? = null
        try {
            if (Lockdown.active(activity)) return invoke.reject(Lockdown.SAID)
            if (Build.VERSION.SDK_INT >= 29) {
                val gallery = activity.contentResolver
                saved = gallery.insert(MediaStore.Video.Media.EXTERNAL_CONTENT_URI, ContentValues().apply {
                    put(MediaStore.Video.Media.DISPLAY_NAME, called)
                    put(MediaStore.Video.Media.MIME_TYPE, "video/mp4")
                    put(MediaStore.Video.Media.RELATIVE_PATH, "${Environment.DIRECTORY_MOVIES}/Ultron")
                    put(MediaStore.Video.Media.IS_PENDING, 1)
                }) ?: throw IOException("no gallery")
                (gallery.openOutputStream(saved) ?: throw IOException("no file")).use { out -> part.inputStream().use { it.copyTo(out) } }
                gallery.update(saved, ContentValues().apply { put(MediaStore.Video.Media.IS_PENDING, 0) }, null, null)
            } else {
                val file = File(activity.getExternalFilesDir(Environment.DIRECTORY_MOVIES) ?: throw IOException("no storage"), called)
                part.copyTo(file, true)
                saved = FileProvider.getUriForFile(activity, "${activity.packageName}.fileprovider", file)
            }
            val out = about(saved)
            video = saved
            invoke.resolve(out)
        } catch (e: Exception) {
            Log.w("Ultron", "Saving a video", e)
            if (Build.VERSION.SDK_INT >= 29) saved?.let { try { activity.contentResolver.delete(it, null, null) } catch (_: Exception) {} } // no half video in the gallery
            invoke.reject("I couldn't save the edited video. Is your phone full?")
        } finally {
            part.delete()
        }
    }

    private fun stop(why: String) {
        try { export?.cancel() } catch (_: Exception) {}
        giveUp?.invoke(why)
    }

    @Command
    fun cancel(invoke: Invoke) {
        main.post { stop("Stopped. The original is untouched."); invoke.resolve() }
    }

    // ----------------------------------------------------------------- sharing
    /** Opens another app with the video or the text in it. What happens there is up to you: nothing is sent from here. */
    @Command
    fun share(invoke: Invoke) {
        if (locked(invoke)) return
        val a = invoke.parseArgs(ShareArgs::class.java)
        val file = if (a.video) video ?: return invoke.reject("Pick a video first.") else null
        if (file == null && a.text.isBlank()) return invoke.reject("There is nothing to share yet.")
        val send = Intent(Intent.ACTION_SEND).setType(if (file == null) "text/plain" else "video/mp4")
        if (a.text.isNotBlank()) send.putExtra(Intent.EXTRA_TEXT, a.text)
        if (a.title.isNotBlank()) send.putExtra(Intent.EXTRA_SUBJECT, a.title).putExtra(Intent.EXTRA_TITLE, a.title)
        if (file != null) {
            send.putExtra(Intent.EXTRA_STREAM, file).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            send.clipData = ClipData.newRawUri("", file)
        }
        activity.runOnUiThread {
            try {
                val pm = activity.packageManager
                if (a.app.isBlank()) {
                    activity.startActivity(Intent.createChooser(send, null))
                    return@runOnUiThread invoke.resolve(JSObject().apply { put("app", "") })
                }
                val takers = pm.queryIntentActivities(send, 0).map { it.activityInfo.packageName }.distinct()
                    .map { pkg -> pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)).toString() to pkg }
                val (label, pkg) = CreatorRules.pick(a.app, takers)
                    ?: return@runOnUiThread invoke.reject("${a.app} isn't on this phone, or it doesn't take ${if (file == null) "text" else "videos"} from other apps.")
                if (PilotRules.blocked(pkg, label)) return@runOnUiThread invoke.reject("I stay out of money and password apps.")
                activity.startActivity(send.setPackage(pkg)) // several places in one app (Reels, Stories): Android asks which
                invoke.resolve(JSObject().apply { put("app", label) })
            } catch (e: Exception) {
                Log.w("Ultron", "Sharing", e)
                invoke.reject("That app didn't open.")
            }
        }
    }

    @Command
    fun copy(invoke: Invoke) {
        val text = invoke.parseArgs(CopyArgs::class.java).text
        activity.runOnUiThread {
            try {
                (activity.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("Ultron", text))
                invoke.resolve()
            } catch (_: Exception) { invoke.reject("I couldn't copy it.") }
        }
    }
}
