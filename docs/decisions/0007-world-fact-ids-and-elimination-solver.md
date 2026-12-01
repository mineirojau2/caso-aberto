# 0002: fact ids encode propositions, and solvability is checked by elimination

Status: accepted for Fase 3 (pending founder review).

Context. The verifier and the fiscal must decide facts without parsing Portuguese statements.
The statements are for dialogue and may be reworded later.

Decision. Each fact id encodes its proposition (`at:<who>:<room>@<HH:MM>`, `crime:…`,
`motive:<who>`). The solvability check is an elimination solver that reads only facts and clues,
and never the culprit field. The verifier then checks that the solver convicts the true culprit.

Consequences. Ids must stay ASCII with no colon or `@` inside names. Renaming a room or
character changes fact ids, so ids change with the spec. The schema is unchanged; the crime
convention (`action` starts with `crime: `) is documented in `docs/world.md`.
