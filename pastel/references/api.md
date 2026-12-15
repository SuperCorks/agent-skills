## API notes

Base URL `https://api.usepastel.com/v1`, `Authorization: Bearer <token>`. Public docs are thin. These calls were confirmed from Pastel's web app bundle and live requests:

| Call | Purpose |
| --- | --- |
| `GET /users/me/access-tokens` | The user's personal access tokens: `name`, `tokenPrefix`, `audience`, `expiresAt`, `lastUsedAt` |
| `GET /users/me/canvases?filters=<json>&offset=&limit=` | Canvases the token can see |
| `GET /canvases/{slug}/subdomain` | One canvas from its share-link slug, including `CanvasRevisions` (versions) |
| `GET /canvases/{canvasId}/annotations` | Every comment on the canvas, all versions |
| `PUT /annotations/{id}` with `{id, status}` | Change a comment's status (also takes `comment` to edit the text) |
| `POST /canvases/{canvasId}/revisions` with `{CanvasId, name, cookies: null, credentials: null}` | Start a new version |
| `PUT /canvas-revisions/{id}`, `DELETE /canvas-revisions/{id}` | Rename or delete a version |
| `POST /annotations/{id}/replies` with `{AnnotationId, comment}` | Reply to a comment |
| `POST`/`DELETE /annotations/{id}/labels/{labelId}`, `POST /annotations/{id}/assigned-user/{userId}` | Labels and assignees |

`GET /canvases/{canvasId}` and `GET /users/me` are not public methods ("Unknown API method"); use the slug lookup and `/users/me/canvases`. `GET /users/me/token` and `POST /users/me/token` need a logged-in browser session. Zapier's Pastel app (`PastelCLIAPI@1.0.3`) has a `Get Comment` trigger (key `annotation`, field `canvas`) that fires on new comments.
