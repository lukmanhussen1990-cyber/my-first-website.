package com.imranrunner.app.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.imranrunner.app.model.PermissionItem
import com.imranrunner.app.model.PermissionKind
import com.imranrunner.app.model.PermissionState
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.ScreenPadding
import com.imranrunner.app.ui.components.TitleBar
import com.imranrunner.app.ui.components.card
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.keyboardInset
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette

/** Title bar and a scrolling column: every page below Profile looks like this. */
@Composable
fun Page(title: String, onBack: () -> Unit, footer: @Composable (() -> Unit)? = null, action: @Composable (() -> Unit)? = null, content: @Composable ColumnScope.() -> Unit) {
    Column(Modifier.fillMaxSize().background(Palette.Background).topInset().keyboardInset(), horizontalAlignment = Alignment.CenterHorizontally) {
        TitleBar(title, onBack, action = action)
        Column(Modifier.widthIn(max = 620.dp).fillMaxWidth().weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = ScreenPadding).padding(top = 6.dp)) {
            content()
            Spacer(Modifier.height(24.dp))
            if (footer == null) Spacer(Modifier.bottomInset())
        }
        if (footer != null) Column(Modifier.widthIn(max = 620.dp).fillMaxWidth().bottomInset().padding(horizontal = ScreenPadding, vertical = 14.dp)) { footer() }
    }
}

@Composable
fun GroupLabel(text: String) = Text(text, Modifier.padding(top = 20.dp, bottom = 8.dp, start = 4.dp), style = AppType.rowTitle, color = Palette.TextSecondary)

@Composable
fun Explain(text: String, modifier: Modifier = Modifier) = Text(text, modifier.padding(horizontal = 4.dp, vertical = 8.dp), style = AppType.small, color = Palette.TextSecondary)

/** One permission, why it is asked, and the button that fits its state. */
@Composable
fun PermissionCard(item: PermissionItem, onAllow: (PermissionKind) -> Unit, modifier: Modifier = Modifier) {
    val icon = when (item.kind) {
        PermissionKind.LOCATION -> AppIcons.Pin
        PermissionKind.ACTIVITY -> AppIcons.Steps
        PermissionKind.NOTIFICATIONS -> AppIcons.Bell
        PermissionKind.BATTERY -> AppIcons.Battery
    }
    Column(modifier.fillMaxWidth().card(border = if (item.kind.required && !item.isFine) Palette.Lime.copy(alpha = 0.6f) else Palette.Border).padding(16.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp)) {
            Icon(icon, null, Modifier.size(24.dp), tint = if (item.isFine) Palette.Lime else Palette.Text)
            Column(Modifier.weight(1f)) {
                Text(item.kind.title, style = AppType.rowTitle)
                Text(if (item.state == PermissionState.GRANTED) "Allowed" else if (item.state == PermissionState.NOT_NEEDED) "Not needed on this phone" else if (item.kind.required) "Needed to record" else "Optional", style = AppType.rowBody, color = if (item.isFine) Palette.Lime else Palette.TextSecondary)
            }
            if (item.isFine) Icon(AppIcons.Check, null, Modifier.size(22.dp), tint = Palette.Lime)
        }
        Text(item.kind.reason, Modifier.padding(top = 10.dp), style = AppType.small, color = Palette.TextSecondary)
        if (!item.isFine) {
            GreyButton(if (item.state == PermissionState.SETTINGS) "OPEN SETTINGS" else "ALLOW", { onAllow(item.kind) }, Modifier.padding(top = 14.dp).fillMaxWidth(), minHeight = 48.dp)
        }
    }
}
