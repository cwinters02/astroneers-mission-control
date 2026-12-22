# Crew sync scripts

Standalone Apps Script projects in cwinterslax15@gmail.com's Drive, deployed as web apps (Execute as: Me, Access: Anyone).

| Script | Sheet | Web app URL |
| --- | --- | --- |
| props.gs (project "Astroneers Props sync") | Astroneers Props | https://script.google.com/macros/s/AKfycbxMw3FVCZlgVuP2plowwD5ewF-4rNJJTbr_Z_0CN7F2HxnW_-O5ay05fllRBV5M-w8KNQ/exec |
| blame.gs (project "Astroneers Blame sync") | Astroneers Blame Votes | https://script.google.com/macros/s/AKfycbymwVKIfyW4LcPXpowroCrBC0vLAvwUVAjK4xR20Q5bJqUpltFKLTdMQwKbMuqKJnRt/exec |

To change a script: edit it in Apps Script, then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy, so the URL stays the same.

## Usage (what gets used)
`usage.gs` goes with the "Astroneers Usage" sheet (id 1DWyFNpvB84isDiJm-NC2MvY025qIxE6HQlM4ASQyGqk). Deployed Dec 17 as the "Astroneers Usage sync" project; its /exec URL is SYNC.usage in index.html. The hidden page `#usage` shows the counts.

## Pins (Dec 2026)
Paste the new `props.gs`, redeploy as a new version of the same deployment (Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy).

Until then pins still work, but each phone keeps its own.
After that, pins follow the picked name to every device. A phone picks up changes when the page is opened or brought back to the front.
