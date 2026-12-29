package com.imranrunner.app.ui.components

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette
import com.imranrunner.app.ui.theme.Shape

enum class Tab(val label: String, val icon: ImageVector, val selectedIcon: ImageVector) {
    HOME("Home", AppIcons.Home, AppIcons.HomeFilled),
    RUN("Run", AppIcons.Runner, AppIcons.Runner),
    HISTORY("History", AppIcons.Bars, AppIcons.BarsFilled),
    PROFILE("Profile", AppIcons.User, AppIcons.User),
}

@Composable
fun BottomNav(selected: Tab?, onSelect: (Tab) -> Unit, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxWidth().background(Palette.NavBar)) {
        HorizontalRule(color = Palette.Border)
        Row(Modifier.fillMaxWidth().bottomInset().height(62.dp).selectableGroup(), horizontalArrangement = Arrangement.SpaceEvenly) {
            Tab.entries.forEach { tab ->
                val on = tab == selected
                val color by animateColorAsState(if (on) Palette.Lime else Palette.Text, tween(180))
                val line by animateDpAsState(if (on) 40.dp else 0.dp, tween(220))
                Column(
                    Modifier
                        .weight(1f)
                        .fillMaxHeight()
                        .selectable(on, remember { MutableInteractionSource() }, androidx.compose.foundation.LocalIndication.current, role = Role.Tab) { onSelect(tab) },
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Icon(if (on) tab.selectedIcon else tab.icon, null, Modifier.padding(top = 9.dp).size(25.dp), tint = color)
                    Text(tab.label, Modifier.padding(top = 3.dp), style = AppType.tiny.copy(fontSize = 12.sp, fontWeight = if (on) FontWeight.SemiBold else FontWeight.Medium), color = color, maxLines = 1)
                    Box(Modifier.padding(top = 4.dp).width(line).height(2.5.dp).clip(Shape.Pill).background(Palette.Lime))
                }
            }
        }
    }
}
