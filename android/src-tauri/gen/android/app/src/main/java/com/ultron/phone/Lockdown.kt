package com.ultron.phone

import android.content.Context
import java.util.concurrent.CopyOnWriteArraySet

/**
 * The emergency stop. While it is on, Ultron does nothing on this phone: no Pilot, no taught tasks, no instant
 * commands, no editing or sharing. It outlives a restart. Anything may switch it on; only your tap on Android's own
 * question (PilotPlugin.release) switches it off, never the AI and never a voice.
 */
object Lockdown {
    const val SAID = "Lockdown is on, so I do nothing. To release it, tap Release in Ultron."
    private const val FILE = "ultron_lockdown"
    private const val ON = "on"
    @Volatile private var known: Boolean? = null
    private val stops = CopyOnWriteArraySet<() -> Unit>()

    /** What must stop the moment lockdown starts. */
    fun onEngage(stop: () -> Unit) { stops.add(stop) }
    fun forget(stop: () -> Unit) { stops.remove(stop) }

    private fun prefs(c: Context) = c.applicationContext.getSharedPreferences(FILE, Context.MODE_PRIVATE)

    fun active(c: Context): Boolean = known ?: synchronized(this) { known ?: prefs(c).getBoolean(ON, false).also { known = it } }

    fun engage(c: Context) {
        known = true // first in memory: what runs now stops even if the disk is full
        prefs(c).edit().putBoolean(ON, true).commit()
        PilotService.on?.halt("Lockdown. I stopped.")
        for (stop in stops) try { stop() } catch (_: Exception) {}
        LockTile.refresh(c)
    }

    /** False when it couldn't be saved: then it stays locked. */
    fun release(c: Context): Boolean {
        if (!prefs(c).edit().putBoolean(ON, false).commit()) return false
        known = false
        LockTile.refresh(c)
        return true
    }
}
