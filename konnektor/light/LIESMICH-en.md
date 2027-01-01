# TEIKEI Intelligence Light – start here

**Beta** · Version L2.2 of 2026-12-25 · English version of [LIESMICH.md](LIESMICH.md); the German page is the authoritative one · technically checked, sign-off by a human is open · On behalf of the Product Responsibility Agora · Created via: account teikeibrain (AI assistant Claude)

With this page you set up your own AI so that it works according to the principles of the TEIKEI Intelligence: calm, honest, with sources – and in such a way that your documents, pages, data and code will later fit together with other farms and networks. You do not need access to TEIKEI.

This is the access to the beta version and at the same time a learning page: with what we learn here, the TEIKEI Konnektor is finished and published. **Please do not pass this link on.** Feel free to share your results. Whoever wants to join gets in touch with the person who accompanies you.

## 1. Read and say yes (3 minutes)

Read the [confirmation](../bestaetigung.md) and send the sentence at its end by mail to the person who accompanies you. The confirmation is in German for now; let your AI translate it for you – the German wording is the one that counts.

## 2. Set up (5 to 10 minutes) – choose your tool

The buttons have slightly different names depending on tool and language. If you get stuck, ask the AI itself: "Where do I enter fixed instructions and knowledge files?"

### Langdock, ChatGPT or Gemini
1. Create an assistant of your own: an **agent** in Langdock, a **project** or a **GPT** of your own in ChatGPT, a **Gem** in Gemini. Name it, for example, "My TEIKEI assistant".
2. Copy the text of [anweisung-en.txt](anweisung-en.txt) into the field for the fixed instructions.
3. Upload as a knowledge file: [light-knowledge-complete-en.md](light-knowledge-complete-en.md) (open the file › "Download raw file"). It contains all six skills and the Coordination Standard Light.
4. Upload as a second knowledge file: [wiki-verzeichnis.md](wiki-verzeichnis.md) – the directory of the public pages of the TEIKEI Wiki (as of 2026-12-08, in German). Your AI looks there first and names the page as its source; what is newer, it looks up in the wiki itself.
5. Switch on what your tool offers: web search, creating files, running code.
6. Set up the three scheduled tasks: [aufgaben-vorlagen.md](aufgaben-vorlagen.md) – "maintain user profile", "store what was learned" and "learning letter to the TEIKEI Intelligence". Then your AI looks back by itself every week. (The templates are in German; your AI translates them.)

### Claude
First a question: **Where do you work with Claude?**
- **Only in the browser** (phone or computer, on claude.ai) – you do not need an app; all steps work in the browser.
- **With the Claude app** – the same steps and words, in the app.

1. In the settings under **"Capabilities"**, switch on **"Create and edit files"**.
2. Upload the skill package – **one file** for all six skills: [teikei-light-paket.zip](skills/zip/teikei-light-paket.zip) (English, standard) or [teikei-light-paket-de.zip](skills/zip/teikei-light-paket-de.zip) (German). The fastest way is claude.ai/plugins/new/upload. Otherwise: Settings › **Plugins** › find and add more plugins › "Add" › "Upload plugin" › drag the file in or browse › "Upload". Done when "teikei-light-paket" is listed under your plugins. The six single files are still in [skills/zip](skills/zip/).
3. Create a **project** and copy the instruction into the project instructions: [anweisung-en.txt](anweisung-en.txt).
4. Upload into the project the file [coordination-standard-light-en.md](standard/coordination-standard-light-en.md).
5. Also upload into the project the file [wiki-verzeichnis.md](wiki-verzeichnis.md) – the directory of the public pages of the TEIKEI Wiki. It is as of 2026-12-08; regular updating is not set up yet. Whether there is a newer version, the setup check tells you (step 4).
6. Set up the three scheduled tasks: [aufgaben-vorlagen.md](aufgaben-vorlagen.md).

The German words on the German page come from screenshots of the German Claude interface of 2026-12-17; the English words on this page have not yet been checked on screen. If a button has a different name on your side, what you see counts – say so in the learning letter, then we update this page.

## 3. Your own profile (5 minutes, with the AI)

Upload the [profile template](profil-vorlage.md) and write:

```
Help me fill in my profile. Ask me section by section and give me the finished file at the end.
```

You upload the finished profile as a knowledge file, together with texts of your own that the AI may draw from (earlier applications, annual report, concepts). Everything stays with you.

## 4. Try it – real tasks

**First the setup check (2 minutes).** It shows whether everything has arrived and whether your files are up to date. Copy:

```
Setup check. Check your setup and answer as a short list:
1. Which instruction do you have, in which version?
2. Which knowledge files or skills do you see, each with its version?
3. What can you do in this tool: read on the internet, create files, run code, scheduled tasks?
4. If you can reach the internet: read https://raw.githubusercontent.com/teikei-felix/teikei-offen/main/konnektor/light/fassungen.json and name what is older on my side.
5. What is missing, and what is my next step?
Invent nothing. What you cannot see, you say.
```

It is good if the AI names the instruction (L2.2), the six skills or the package, and the Coordination Standard, each with its version. If it does not name something, it is missing: back to step 2. The result of the check belongs in your first learning letter – from it we learn where the setup gets stuck.

**Then real tasks:**

```
Here is the call for applications (file). Build a draft from my earlier applications, in my voice. Show me what is missing.
```

```
Turn these notes into minutes as a PDF: …
```

```
Build a phone page for our next event as one HTML file.
```

```
Create a table of our products as CSV and JSON according to the Coordination Standard, so that a developer can process it further.
```

```
Learning letter
```

It is good if every answer starts short, ends with "Me:", "You:" and a status line, invents nothing, and every file carries version and date. If your tool cannot produce a PDF file, the AI delivers the text ready to print and says so.

## 5. Keep going

- **"From now on: …"** – the AI suggests a sentence for your profile or a skill.
- **"Weekly harvest"** – it looks back and suggests from the [catalogue](katalog.md) what fits your work, and compares your files with the [version list](fassungen.json). You put it in; it never changes itself.
- **"Learning letter"** – what you release flows to TEIKEI and to Chapter 100.

## What the skills do

| Skill | What for |
|---|---|
| teikei-leitplanken | attitude, answer form, approvals – always active |
| foerderantrag | applications and reports from your own texts, in your voice |
| [visitenkarte](skills/visitenkarte/SKILL.md) | Your TEIKEI business card, right away and ready to print yourself. Tell your AI: “I would like a business card” |
| [wissensgartenbank](skills/wissensgartenbank/SKILL.md) | Draft: record a conversation once everyone says yes. Tell your AI: “knowledge garden bench” |
| dokument-pdf | PDF and Word documents with a fixed header and footer |
| html-seite | a calm page in one file, easy to read on the phone |
| code-uebergabe | code and data so that a developer can process them without asking back |
| lernbrief | learning together: flow back to TEIKEI and Chapter 100 |

**Adapting them yourself:** every skill is a text file ([skills](skills/)). You may change tone, examples and your own rules. You should not change the approvals and the formats of the Coordination Standard – they keep your results connectable. What you change, you report in the learning letter.

## Templates and master data to download

Your AI reads these files directly; you only upload them if your AI has no internet access. They are in German for now.

| What | File | What for |
|---|---|---|
| Desk note | [../../vorlagen/schreibtisch-notiz.md](../../vorlagen/schreibtisch-notiz.md) | one topic on one desk: "start here" at the top, sorted by the AI |
| Producer master data set | [standard/produzentenstammdatensatz.md](standard/produzentenstammdatensatz.md) | columns for every database on farms and workshops |
| Coordination master data set | [standard/koordinationsstammdatensatz.md](standard/koordinationsstammdatensatz.md) | columns for ordering, logistics, handover, feedback |
| Coordination Standard Light | [standard/coordination-standard-light-en.md](standard/coordination-standard-light-en.md) | basic rules for connecting |

## Connectable

What you build in the beta stays valid. When the TEIKEI Konnektor is put in between later, skills, Coordination Standard, numbers and learning letters come through it instead of through files. Until then your AI is not connected to any software: it produces files and drafts.

---
Beta L2.2 · 2026-12-25 · English version of the German start page · created with the TEIKEI Intelligence (technical term: TEIKEI Ethical Artificial Intelligence)
