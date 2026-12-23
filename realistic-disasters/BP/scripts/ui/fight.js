// The big FIGHT button for touch screens whose jump and sneak buttons do not reach the script inside the worm.
import { system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { tr } from "../core/util.js";

/** Shows the button again and again until "more" says that it is over. "tap" is called for every press. */
export function fightForm(player, tap, more) {
  if (!player.isValid || !more()) return;
  new ActionFormData()
    .title(tr("rdp.fight.title"))
    .body(tr("rdp.fight.body"))
    .button(tr("rdp.fight.button"))
    .show(player)
    .then((r) => {
      if (!more()) return;
      if (r.selection === 0) tap();
      system.runTimeout(() => fightForm(player, tap, more), r.selection === 0 ? 1 : 6);
    })
    .catch(() => {});
}
