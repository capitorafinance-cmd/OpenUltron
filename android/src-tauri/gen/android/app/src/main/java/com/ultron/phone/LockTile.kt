package com.ultron.phone

import android.annotation.SuppressLint
import android.app.PendingIntent
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService

/**
 * "Ultron STOP" in the panel you pull down from the top: one tap, in any app and on the lock screen.
 * It only ever locks. Tapped while locked it opens Ultron, where you can release it.
 */
class LockTile : TileService() {
    override fun onStartListening() = draw()

    override fun onClick() {
        if (!Lockdown.active(this)) { Lockdown.engage(this); draw(); return }
        val app = packageManager.getLaunchIntentForPackage(packageName)?.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) ?: return
        unlockAndRun { open(app) }
    }

    @SuppressLint("StartActivityAndCollapseDeprecated")
    private fun open(app: Intent) {
        if (Build.VERSION.SDK_INT >= 34) startActivityAndCollapse(PendingIntent.getActivity(this, 0, app, PendingIntent.FLAG_IMMUTABLE))
        else @Suppress("DEPRECATION") startActivityAndCollapse(app)
    }

    private fun draw() {
        val locked = Lockdown.active(this)
        val tile = qsTile ?: return
        tile.state = if (locked) Tile.STATE_ACTIVE else Tile.STATE_INACTIVE
        tile.label = getString(if (locked) R.string.lock_tile_on else R.string.lock_tile)
        tile.updateTile()
    }

    companion object {
        fun refresh(c: Context) = try { requestListeningState(c, ComponentName(c, LockTile::class.java)) } catch (_: Exception) {}
    }
}
