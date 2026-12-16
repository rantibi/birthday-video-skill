# Step 4: Who is who (a stop step)

Do not build a timeline before this step is answered. The answer tells you who to focus on (whose photos
belong in which chapter, who ends the film), and the names let the family give notes by name later:
"remove the photo with Dana and put one with Uri", "Dana's photo at 1:12 is not flattering".

## 4.1 The sheet
```
python $BV/cluster.py                 # -> people/who_is_who.jpg, people/clusters.tsv
```
It groups the faces in the current picks (picks.tsv) into numbered people, largest groups first.

## 4.2 The question (its own message, nothing else in it)
Send `who_is_who.jpg` and ask, in the user's language:
> Who is each number, and how is he or she related to <name>? Several numbers can be the same person.
> Numbers you don't know can stay empty.

Unlike the intake, do not move on with a partial answer here: if the main person's close family
(partner, children, grandchildren) is missing from the answer, ask once more for just those.

## 4.3 Save it
- `people/names.tsv`: number, name, relation to the main person (one line per number; the same name on several
  lines is fine):
  ```
  1	Ruth	the main person
  2	David	husband
  5	Dana	daughter
  ```
- The family tree in NOTES.md (parents, siblings, partner, children and their partners, grandchildren).
  It drives the chapters (childhood, wedding, young family, grandchildren) and the ending (the nuclear family,
  then the wider family before it).
- Running `cluster.py` again (after changing the picks) renumbers the groups. It carries the names to the new
  numbers by face (`people/faces.npy`, private like every face file) and lists the new groups without a name.

## 4.4 Using the names
```
python $BV/who.py names                 # everyone, relation, how many photos
python $BV/who.py photos Dana           # prep keys of the photos with Dana (to find a replacement)
python $BV/who.py in 3 Dana             # where Dana is on screen in version 3 (film time)
python $BV/who.py at 3 1:12 2:40        # what is on screen at 1:12 and 2:40 of version 3, and who is in it
```
`who.py at` counts the `talk` items, so the times match what the family sees in the film.
