# Crew sync scripts

Standalone Apps Script projects in the owner's Google account, deployed as web apps (Execute as: Me, Access: Anyone).

| Script | Sheet | Web app URL |
| --- | --- | --- |
| props.gs (project "Astroneers Props sync") | Astroneers Props | https://script.google.com/macros/s/AKfycbxMw3FVCZlgVuP2plowwD5ewF-4rNJJTbr_Z_0CN7F2HxnW_-O5ay05fllRBV5M-w8KNQ/exec |
| blame.gs (project "Astroneers Blame sync") | Astroneers Blame Votes | https://script.google.com/macros/s/AKfycbymwVKIfyW4LcPXpowroCrBC0vLAvwUVAjK4xR20Q5bJqUpltFKLTdMQwKbMuqKJnRt/exec |

To change a script: edit it in Apps Script, then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy, so the URL stays the same.

## Usage (what gets used)
`usage.gs` goes with the "Astroneers Usage" sheet (id 1DWyFNpvB84isDiJm-NC2MvY025qIxE6HQlM4ASQyGqk). Deployed Dec 17 as the "Astroneers Usage sync" project; its /exec URL is SYNC.usage in index.html. The hidden page `#usage` shows the counts.

## Safety update (Dec 22, 2026): paste all three again
Do this for each project: open it, replace all the code with the file here, Save, then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy.

| File | Project | What the new version adds |
| --- | --- | --- |
| props.gs | Astroneers Props sync | Drops bad pins, sets the pin time itself, refuses broken picks or bets, keeps old rows in a "State backup" tab |
| blame.gs | Astroneers Blame sync | Refuses oversized or unknown posts |
| usage.gs | Astroneers Usage sync | Refuses oversized or unknown posts, stores formula text as plain text |

The site works with the old scripts until then.

- **Pins** follow the picked name to every device, up to 200 each.
- **Undo a bad save:** copy columns C onward of a "State backup" row over columns B onward of that player's row in "State". The tab keeps the last 30 rows per player, newest at the bottom.
- **Picks and bets:** the phone reads the sheet, merges, then posts. The newest change to a pick wins. Nothing is posted when the sheet doesn't answer.
- **Test before pasting:** `NODE_PATH=$(npm root -g) node tests/sync.cjs` runs these files against a pretend sheet. `tests/old/` holds earlier versions of props.gs, to check the site still works with them.
