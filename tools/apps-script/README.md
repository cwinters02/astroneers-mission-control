# Crew sync scripts

Standalone Apps Script projects in cwinterslax15@gmail.com's Drive, deployed as web apps (Execute as: Me, Access: Anyone).

| Script | Sheet | Web app URL |
| --- | --- | --- |
| props.gs (project "Astroneers Props sync") | Astroneers Props | https://script.google.com/macros/s/AKfycbxMw3FVCZlgVuP2plowwD5ewF-4rNJJTbr_Z_0CN7F2HxnW_-O5ay05fllRBV5M-w8KNQ/exec |
| blame.gs (project "Astroneers Blame sync") | Astroneers Blame Votes | https://script.google.com/macros/s/AKfycbymwVKIfyW4LcPXpowroCrBC0vLAvwUVAjK4xR20Q5bJqUpltFKLTdMQwKbMuqKJnRt/exec |

To change a script: edit it in Apps Script, then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy, so the URL stays the same.

## Usage (what gets used)
`usage.gs` goes with the "Astroneers Usage" sheet (id 1DWyFNpvB84isDiJm-NC2MvY025qIxE6HQlM4ASQyGqk). Deploy it the same way as the others, then put its /exec URL in `SYNC.usage` in index.html. Until then, counts stay on each phone. The hidden page `#usage` shows the counts.
