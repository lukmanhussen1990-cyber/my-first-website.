package com.imranrunner.app.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.imranrunner.app.ui.components.BigButton
import com.imranrunner.app.ui.components.GreyButton
import com.imranrunner.app.ui.components.Segmented
import com.imranrunner.app.ui.components.TitleBar
import com.imranrunner.app.ui.icons.AppIcons
import com.imranrunner.app.ui.platform.bottomInset
import com.imranrunner.app.ui.platform.topInset
import com.imranrunner.app.ui.theme.AppType
import com.imranrunner.app.ui.theme.Palette

data class ShareState(
    val look: ShareLook = ShareLook.MAP,
    /** The finished picture, exactly as it will be sent. */
    val image: ImageBitmap? = null,
    val hasRoute: Boolean = true,
    val hasPhoto: Boolean = false,
    val instagram: Boolean = false,
    val note: String? = null,
)

class ShareActions(val onLook: (ShareLook) -> Unit = {}, val onPhoto: () -> Unit = {}, val onShare: () -> Unit = {}, val onInstagram: () -> Unit = {}, val onSave: () -> Unit = {}, val onBack: () -> Unit = {})

@Composable
fun ShareScreen(state: ShareState, actions: ShareActions) {
    Column(Modifier.fillMaxSize().background(Palette.Background).topInset().bottomInset(), horizontalAlignment = Alignment.CenterHorizontally) {
        TitleBar("SHARE", actions.onBack)
        Box(Modifier.weight(1f).fillMaxWidth().padding(horizontal = 24.dp), contentAlignment = Alignment.Center) {
            val shape = RoundedCornerShape(18.dp)
            Box(Modifier.fillMaxHeight().aspectRatio(ShareCard.WIDTH / ShareCard.HEIGHT.toFloat(), matchHeightConstraintsFirst = true).clip(shape).background(Palette.Card).border(1.dp, Palette.Border, shape), contentAlignment = Alignment.Center) {
                if (state.image != null) Image(state.image, "The picture that will be shared", Modifier.fillMaxSize()) else CircularProgressIndicator(Modifier.size(30.dp), color = Palette.Lime, strokeWidth = 2.5.dp)
            }
        }
        Column(Modifier.widthIn(max = 520.dp).fillMaxWidth().padding(horizontal = 18.dp).padding(top = 14.dp, bottom = 14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            Segmented(ShareLook.entries, state.look, { if (it == ShareLook.PHOTO && !state.hasPhoto) actions.onPhoto() else actions.onLook(it) }, { it.label })
            if (state.look == ShareLook.PHOTO) GreyButton("CHOOSE ANOTHER PHOTO", actions.onPhoto, Modifier.fillMaxWidth(), icon = AppIcons.Image, minHeight = 46.dp)
            if (state.note != null) Text(state.note, Modifier.fillMaxWidth(), style = AppType.small, color = Palette.TextSecondary, textAlign = TextAlign.Center)
            val ready = state.image != null
            if (state.instagram) {
                BigButton("INSTAGRAM STORY", actions.onInstagram, Modifier.fillMaxWidth(), icon = AppIcons.Camera, enabled = ready)
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    GreyButton("SAVE", actions.onSave, Modifier.weight(1f), icon = AppIcons.Download, enabled = ready)
                    GreyButton("MORE", actions.onShare, Modifier.weight(1f), icon = AppIcons.Share, enabled = ready)
                }
            } else {
                BigButton("SHARE", actions.onShare, Modifier.fillMaxWidth(), icon = AppIcons.Share, enabled = ready)
                GreyButton("SAVE TO GALLERY", actions.onSave, Modifier.fillMaxWidth(), icon = AppIcons.Download, enabled = ready)
            }
        }
    }
}
