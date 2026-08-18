# First Wandsmen

The Foundation believes its archives are closed.

This is understandable. Their terminals require credentials, their records sit behind internal networks, and several of their archivists are armed. From inside their reality, the system probably appears quite secure.

From outside, however, the matter is more complicated.

Some years ago, a Wandsman following a damaged citation through three abandoned catalogues found himself reading a Foundation containment file from a machine which had never belonged to the Foundation. The record was current. Its attachments worked. More importantly, when he requested another designation, the catalogue answered.

Nobody has yet produced a satisfactory explanation.

The working theory is that the Foundation has accumulated enough anomalous databases, extradimensional relays, mirrored sites, archival backups, emergency networks, compromised terminals, and poorly understood information systems that somewhere along the way their library acquired a door they never built.

We call that door the **Spyder**.

The Spyder is not clever. It does not know what an SCP is, why the Foundation fears it, or whether the page it has entered contains a Euclid-class organism, a dead god, or seventeen pages of argument about proper containment-chamber humidity.

Give it a designation and it goes looking.

It enters the catalogue, finds the corresponding record, crawls through reachable addenda, strips away the machinery of the local archive, and returns carrying whatever it could recover.

What comes back is handed to the **Librarian**.

The Librarian is even less adventurous. It does not cross realities, inspect containment cells, or argue with Foundation webmasters. It keeps the shelves. It remembers what has already been brought home, where it was placed, and what must be removed when a correspondent decides that keeping three copies of SCP-173 was sufficient after all.

Together they form **First Wandsmen**: a small field archive for correspondents, itinerant scholars, and anyone else who considers *CLASSIFIED — FOUNDATION PERSONNEL ONLY* to be useful bibliographic information rather than a serious objection.

The Foundation contains.

We collect.

The Foundation restricts access.

We make copies.

And until they discover where the door is, we intend to keep it open.

The principal retrieval instrument is `scp_spyder.py`.

Shelfkeeping is handled by `librarian.py`.

---

## I. Preparing the Instrument

The current model expects **Python 3.11**.

The preferred provisioning procedure is:

```bash
pipenv install
pipenv shell
```

Where Pipenv is unavailable:

```bash
pip install requests beautifulsoup4 html2text
```

A Wandsman operating from an unfamiliar machine is advised to provision before departure. Installing dependencies while stranded inside someone else's archive is possible, but undignified.

---

## II. Sending Out the Spyder

To retrieve a single Foundation record:

```bash
python scp_spyder.py 1000
```

Several designations may be given at once:

```bash
python scp_spyder.py 010 1000 173
```

Unless another shelf is specified, recovered material is deposited here:

```text
Articles/html/
Articles/md/
```

Where the Foundation has made its classification sufficiently legible, the Spyder records it in the filename:

```text
Articles/md/[SCP-1000] | Keter.md
Articles/html/[SCP-010] | Safe.html
```

Classification is reproduced as catalogue information, not endorsed as ontology.

---

## III. Choosing What the Spyder Brings Back

For a plain travelling transcription:

```bash
python scp_spyder.py 1000 --format md
```

For the cleaned source record:

```bash
python scp_spyder.py 1000 --format html
```

To establish another shelf:

```bash
python scp_spyder.py 1000 --output-dir MyArticles
```

To hear more of what the Spyder is doing:

```bash
python scp_spyder.py 1000 --verbose
```

---

## IV. Photographs, Recordings, and Attached Evidence

Attachments are useful.

Attachments also have an unfortunate tendency to contain faces, voices, cognitohazards, executable theology, or several hundred megabytes of someone's security footage.

Choose accordingly.

To leave them where they were found:

```bash
python scp_spyder.py 1000 --media remove
```

This is the default.

To preserve only their location:

```bash
python scp_spyder.py 1000 --media links
```

The archive will contain a reference such as:

```text
[Media: image caption] https://scp-wiki.wikidot.com/local--files/...
```

To bring the attachment home:

```bash
python scp_spyder.py 1000 --media download
```

Recovered media is shelved beneath:

```text
Articles/media/scp-1000/
```

and references inside the copied record are rewritten toward the local files.

The Spyder recognizes conventional SCP image blocks as well as loose `img`,
`iframe`, `embed`, `video`, and `audio` elements.

Interwiki frames and similar catalogue furniture are generally left behind.

---

## V. The Librarian

The Librarian does not retrieve records.

The Librarian remembers where we put them.

To ask what is currently on the shelves:

```bash
python librarian.py --list
```

To remove selected designations:

```bash
python librarian.py --delete 010 1000
```

To clear the archive entirely:

```bash
python librarian.py --delete all
```

The Librarian will obey this instruction without asking whether you meant it.

This is considered a feature.

---

## VI. What the Spyder Actually Does

In ordinary operation, the Spyder:

1. locates the body of the Foundation record,
2. strips away known catalogue machinery,
3. follows supported offset addenda,
4. preserves useful document structure,
5. translates the recovered material through `html2text`,
6. and returns the result to the local archive.

We are interested in the document, not the desk it happened to be sitting on.

---

## VII. A Note on Hostile Records

Not every document wishes to be archived.

Foundation catalogues are known to contain memetic instructions, antimemetic absences, cognitohazardous typography, self-modifying records, hostile embedded media, ontologically significant formatting, documents which notice when they are being read, and documents which become substantially less cooperative after noticing.

The Spyder is not a Wandsman.

It cannot recognize a warning merely because the warning is screaming.

A successful acquisition therefore means only that something was brought back. It does **not** mean that what was brought back is complete, inert, truthful, singular, or safe to open.

Particular caution is advised when:

* the recovered document refers to passages which are not present,
* the same retrieval produces different text twice,
* an attachment appears which was not requested,
* the classification changes after acquisition,
* the Librarian reports a designation nobody remembers collecting,
* or the document begins addressing the reader directly.

Do not destroy such records merely because they are strange.

Quarantine a copy.

Send another to a different catalogue.

Ask another Wandsman what they see.

Knowledge is often most valuable precisely where consensus becomes difficult.

---

## VIII. Standing Instruction

The First Wandsmen maintain no canonical shelf.

A recovered record should be copied.

A useful copy should be cleaned.

A cleaned copy should be sent onward.

If a library exists in only one place, then it is already burning.
