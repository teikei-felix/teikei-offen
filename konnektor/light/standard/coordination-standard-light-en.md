# Coordination Standard – Light (preliminary version)

Version L0.8 of 2027-01-02 · **Draft** · On behalf of the Product Responsibility Agora · English version of [koordinationsstandard-light.md](koordinationsstandard-light.md); the German version is the authoritative one. Field names stay in German in both versions – they are the technical names and must not be translated.

**What this is:** The few format rules that already apply today, so that documents, pages, data and code fit together later. The idea behind it: only the joints are standardised – like an M10 screw – not how a farm or a region works on the inside.
**What this is not:** the complete TEIKEI Coordination Standard. The producer master data set and the coordination master data set have been lying next to this file since 2026-12-14 (produzentenstammdatensatz.md, koordinationsstammdatensatz.md); their field names are the columns of every database; both are still drafts. If you build productive software for several farms, ask first (learning letter, item "teikei").

## 1. General formats
- Character set UTF-8. Date `YYYY-MM-DD`, time `HH:MM` with time zone (ISO 8601).
- Quantities always with the unit in its own field: `menge` (number, dot as decimal sign) and `einheit` (`kg`, `g`, `l`, `ml`, `stueck`, `kiste`, `palette`).
- Amounts of money: `betrag` (number) and `waehrung` (`EUR`, `CHF`); never in learning letters.
- Bridges to other norms, as fields: `land` according to ISO 3166-1 (`DE`, `CH`, `GR`), `sprache` according to ISO 639-1 (`de`, `en`), `waehrung` according to ISO 4217. Other norms serve the translation to the outside, not as a yardstick for the inside.
- Field names in lower case, without umlauts, with underscore: `erfasst_am`, `mindest_bestand`.
- Open formats: Markdown, CSV (separator `;`, header row), JSON.

## 2. Origin – in every record and every document
| Field | Meaning |
|---|---|
| `quelle` | who knows it or produced it (farm or workshop; a person only with consent) |
| `erfasst_am` | date |
| `fassung` | A1, A2 … draft; R1.0 … released |
| `freigabe` | `privat` · `teikei` · `chapter100` |
| `erstellt_ueber` | tool, for example "Claude (AI assistant)" |

Editing and source stay distinguishable: what the AI has summarised is marked as such.

## 3. Naming book and numbering system – they exist, and they already apply

The Open Coordination Standard includes the **naming book**: naming and numbering for cooperative food networks in Europe. It includes the **numbering systems** that the networking across countries works with – for system participants, farms and producers, articles, lots and receipts. They are designed for all of Europe, in every language. Both are still drafts and not openly published. The structure of the numbers is deliberately not on this page; you get a number individually, on request.

### 3.1 The frame – seven sentences on identifiers at the joint
Wherever two farms, warehouses or programs hand something over to each other, the following applies to every identifier:
1. **Unique** – one identifier means exactly one thing.
2. **Continuous** – it stays the same at every station.
3. **Forever** – what has been assigned stays; never reuse it for something else.
4. **Your own stays your own** – you keep your own numbers; they stand next to the shared one. Example: the farm writes "crate 7 of 4 July", the warehouse "L-0815" – the delivery note shows both.
5. **Whoever assigns keeps the list.**
6. **No persons** – identifiers contain no names of people.
7. **The format is free** – at the joint it matters that the identifier holds, not what it looks like.

### 3.2 How you apply it today
- **In every record:** `kennung` (your own; only A–Z, 0–9 and hyphen), `kennung_teikei` (empty until assigned) and `alias` (list of other numbers with their system, for example GTIN). Other and existing numbers are never replaced, only placed next to it.
- **A number only where it is needed:** when something refers to it, when there are many of the same kind, when law or proof requires it, when it has to survive moves, or when a machine has to match it. Otherwise date and topic are enough.
- **Names of files and folders:** from large to small – `YYYY-MM-DD – topic – kind – origin – identifier`. The date means the date of creation. The identifier stands at the end, only if there is one.
- **Name before number:** where a human reads, the name comes first, then the number. References hang on the number.
- **Overwrite nothing, delete nothing:** new version = new file; the old one goes into a folder `_verlauf`.
- **One thing, one place:** every matter has exactly one folder.
- **Roles instead of persons** in rules, registers and pages. "System participant", never "customer".
- **"Draft" in the name** for everything about prices, money, law and contracts, until a human signs it off.
- **Level** of every offer: super-local · local · regional · national · europe-regional · international (as values of the field `ebene`: `super-lokal`, `lokal`, `regional`, `national`, `europa-regional`, `international`).

### 3.3 For productive software
If you build a database, an inventory system, an ordering system or an interface, you use the numbering systems from the start: write "request numbering system" in the learning letter under "teikei", or talk to the person who accompanies you. Until then, do not invent number ranges of your own that look like a standard; mark preliminary identifiers as "preliminary". Touchstone: if an expansion step breaks an existing number, it is wrong.

## 4. Farm or workshop – preliminary fields (precursor of the producer master data set)
`kennung`, `kennung_teikei` (empty until assigned), `alias`, `name`, `art` (hof · werkstatt), `ebene` (required, several possible), `land`, `region`, `standort`, `liefergebiet`, `sprachen`, `erzeugnisse`, `arbeitsweise`, `nachweise` (certificates), `verfuegbarkeit`, `webseite`, `einverstaendnis`, plus the origin fields from section 2. File: `stammdaten.json`. Only fill in what is true; leave empty instead of guessing. Addresses, quantities, costs and prices do not belong in this file.

## 5. Chapter 100
A contribution for Chapter 100 needs: `titel`, `text` (in your own words), `thema`, `quelle`, `erfasst_am`, `freigabe: chapter100`. The chapter number is assigned by the editorial team.

## 6. Design
Fonts: Oswald (titles), Nunito (text). Calm, a lot of white space, one highlighted action button per page. Colours (status: proposal): black `#000000`, white `#FFFFFF`, light grey `#E3E1DD`, petrol `#002C3B` (active elements), mint `#C2F3C5` (questions), lime `#EDFF6C` only for the one action button, with black text on it. Prints and PDFs always light.

## 7. Versions and path of change
Adopted on 2026-12-14. When templates, rules or master data sets change, everyone should learn about it: people in their notes, AIs in their documents, and own systems that run decentrally.
1. **One source:** every version and its list of changes are here in teikei-offen and can be mirrored anywhere with `git pull`, even without a permanent connection.
2. **Every template names its version:** an AI compares the version with the source and adds what is new with the line "⤓ New template". Existing content stays unchanged.
3. **Additive only:** new versions add, they take nothing away. If something has to go after all, it is announced with a deadline.
4. **Deadline:** an old version stays valid for twelve months.
5. **Notice:** important changes go as a message to everyone who works with the standard.
6. **Version list for machines:** the file [fassungen.json](../fassungen.json) names version, date and checksum for every file of the Light version. An AI with internet access reads it and tells you what is older on your side; without internet access you compare the version in the head of your file with the list.

## 8. Working with AI without wasting computing power
With every message, an AI reads the whole conversation again. The longer it stays open, the more each further answer costs, in money and in electricity. So this applies to everyone who works with AI under this standard:
1. **Finished means closed.** Once the goal is reached and checked, the AI saves the status and closes the conversation itself. This is not the human's job.
2. **Long means stages.** If the work never quite ends, the AI writes the status into a short file after each stage: goal, what is done, what is open, decisions, links. A fresh conversation continues from there.
3. **Only what is waiting stays open:** for a decision, a check, an answer or a date.
4. **Recurring work runs in a fresh, small conversation** and only as often as there is something new.
5. **Read what exists first, then compute.** Savings come from less rereading, never from less checking.

## 9. Working well together
How people and AI work together without searching or asking twice:
1. **A picture to upload comes with its name.** When the AI shows a picture, an icon or a file that a person is to upload somewhere, the exact file name with its extension stands alone in a code block next to it. That way it can be copied and searched for.
2. **Store first, then ask.** Before the AI asks for the upload, it checks that the file is stored under exactly this name in the place where the person will look.

---
Coordination Standard Light · Draft L0.8 · 2027-01-02 · L0.8: section 9 on working well together · L0.7: section 8 on computing power · created with the TEIKEI Intelligence (technical term: TEIKEI Ethical Artificial Intelligence)
