package com.vesperos.assistant

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.content.Intent
import android.os.Build
import android.service.quicksettings.Tile
import android.service.quicksettings.TileService
import android.widget.RemoteViews

/**
 * VESPER OS v11 — One-Tap Android Quick Settings Tile (launches Voice/Camera Co-Pilot).
 */
class VesperQuickTileService : TileService() {
    override fun onStartListening() {
        super.onStartListening()
        qsTile?.apply {
            state = Tile.STATE_ACTIVE
            label = "VESPER"
            updateTile()
        }
    }

    override fun onClick() {
        super.onClick()
        val intent = Intent(this, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            putExtra("vesper_quick_mode", "voice_and_vision")
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            val pi = PendingIntent.getActivity(this, 101, intent, PendingIntent.FLAG_IMMUTABLE)
            startActivityAndCollapse(pi)
        } else {
            @Suppress("DEPRECATION")
            startActivityAndCollapse(intent)
        }
    }
}

/**
 * VESPER OS v11 — Home Screen One-Tap Widget.
 */
class VesperHomeWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, appWidgetManager: AppWidgetManager, appWidgetIds: IntArray) {
        for (widgetId in appWidgetIds) {
            val intent = Intent(context, MainActivity::class.java).apply {
                putExtra("vesper_quick_mode", "voice")
            }
            val pi = PendingIntent.getActivity(context, 202, intent, PendingIntent.FLAG_IMMUTABLE)
            val views = RemoteViews(context.packageName, context.resources.getIdentifier("vesper_widget", "layout", context.packageName))
            val btnId = context.resources.getIdentifier("vesperWidgetBtn", "id", context.packageName)
            if (btnId != 0) views.setOnClickPendingIntent(btnId, pi)
            appWidgetManager.updateAppWidget(widgetId, views)
        }
    }
}
