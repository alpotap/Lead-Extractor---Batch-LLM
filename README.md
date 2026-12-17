# Lead Extractor

[![License](https://img.shields.io/github/license/alpotap/Lead-Extractor---Batch-LLM)](LICENSE) [![Last commit](https://img.shields.io/github/last-commit/alpotap/Lead-Extractor---Batch-LLM)](https://github.com/alpotap/Lead-Extractor---Batch-LLM/commits/main) [![Repository size](https://img.shields.io/github/repo-size/alpotap/Lead-Extractor---Batch-LLM)](https://github.com/alpotap/Lead-Extractor---Batch-LLM) [![GitHub stars](https://img.shields.io/github/stars/alpotap/Lead-Extractor---Batch-LLM)](https://github.com/alpotap/Lead-Extractor---Batch-LLM/stargazers) [![Open issues](https://img.shields.io/github/issues/alpotap/Lead-Extractor---Batch-LLM)](https://github.com/alpotap/Lead-Extractor---Batch-LLM/issues) [![Top language](https://img.shields.io/github/languages/top/alpotap/Lead-Extractor---Batch-LLM) ](https://github.com/alpotap/Lead-Extractor---Batch-LLM)

A local-first lead extractor and manager for any businesses. No lengthy configurations

Extract data from webpages automatically - all you need is a URL!

# How does it work? (simple workflow)

1. Find the website of the business you want to add to your leads (for example if you find them on Google maps).
2. Copy the URLs to their "Contact Us" or "About" page.
3. Paste the URL in the tool. 
   The tool will process the data automatically, using your Ollama.
4. Use the data! The tool will find:
   **Contacts, emails, addresses, working hours, business definitions, links to socials** and assign **categories**.

Watch the video to see it in action

[![Watch the video](https://img.youtube.com/vi/svA6KY2tfQg/0.jpg)](https://youtu.be/svA6KY2tfQg)

You want a faster way? Read the detailed guide below

## Start the app (Fast start suitable for 99% users)

Requirement: configure a supported AI endpoint (Ollama and OpenAI-compatible APIs are supported).

1. Download **Lead-Extractor-Windows.zip** from the [GitHub Releases](https://github.com/alpotap/Lead-Extractor---Batch-LLM/releases) page.
   You can do this and skip to step 3
   ```git clone https://github.com/alpotap/Lead-Extractor---Batch-LLM```
2. Extract the zip it to a folder you can write to.
3. Double-click **Start Lead Desk.bat** inside the extracted folder.
   First time will take a couple of minutes. After this - 3 seconds to start.
4. Keep the launcher window open while using the app.
   If no python is found - it will install it automatically.
5. Your default browser will open the app automatically.
   On the host computer, open http://localhost:8501. To connect from another device on the same network, use the LAN address shown in the app sidebar under **Network access**.
6. Use the App!

Note: If Ollama is unavailable, you can still browse and edit existing company records, but the app cannot extract new leads until Ollama is running.

<!-- Screenshot: app setup and model selection -->

## How to use Lead Extractor

### 0. Setup

The app is ready to work immediately, but you can change a few things to make it more convenient.

1. Settings:
   
   1. Data location:
      
      1. Click the settings icon
      
      ![](assets/2026-11-19-13-43-22-image.png)
      
      2. Change the Lead data folder to a custom directory.
         After saving, the app will build the data structure automatically. If there is no folder it will be created.
      
      ![](assets/2026-10-21-12-20-13-image.png)e
   
   2. Models:
      
      1. Local Ollama
         
         1. Change the model - they are auto discovered so you can select from the drop down.
            Note - you don't need a smart model. The tools is built to do simple tasks so no thinking is required. (Save your tokens for other things).
      
      ![](assets/2026-10-21-12-20-53-image.png)
      
      2. Change the URL if the Ollama client is installed elsewhere.
         You will have the option to add an API key but its not required.
      
      ![](assets/2026-10-21-12-21-34-image.png)
      
      3. Another service::
         
         1. Set the URL to whatever you need (Groq and nVidia provide free API keys)
         
         2. Set your API key. Note - the API key is not stored securely, the app is intended to be used locally and not exposed to users of the internet.
            The app saves it in config/secrets.json
         
         3. Enter the model name.
      
      ![](assets/2026-11-19-13-44-30-image.png)
      
      4. Save settings.
      
      ![](assets/2026-11-19-13-45-11-image.png)

2. Create a folder - They are used to distinguish business types in case you generate leads for multiple industries
   
   ![](assets/2026-11-19-13-46-29-image.png)

3. Add and use categories
   The app figures out and assigns categories automatically based on context of your inputs.
   
   1. Open the **Categories** tab to manage categories and subcategories.
      
      ![](assets/2026-10-21-12-27-35-image.png)
   
   2. To create a new main category, enter its name. To add subcategories to an existing category, choose it from **Add subcategories to**. You can paste multiple subcategories, one per line.
   
   3. Select **Save categories**. The category tree is saved in `LeadData/categories.json` and is available when editing company records and during future Ollama extractions.
      
      ![](assets/2026-10-21-12-29-06-image.png)
      
      3. To remove a category, choose it under **Delete a category or subcategory** and select **Delete category**. 
         This also removes its subcategories from future choices. To remove only one subcategory, select its parent and child, then select **Delete subcategory**.
      
      ![](assets/2026-10-21-12-29-56-image.png)
* Removing a category or subcategory only changes the taxonomy offered for new work. Existing company records keep their assigned category and subcategory; the old value remains available on that company’s edit form. Re-adding a built-in category makes it available again.

* A fresh install starts without preset categories; unassigned category values display as `—` until you add categories.

### 1. Add source material

There are 4 ways to add source material
NOTE: if you add multiple sources for the same company - all details will be merged. 

1. From URL (Slow because you do one at a time)
   The tool downloads the HTML file and processes it automatically. There is a 10 second cooldown to let the page load before its is downloaded.
   
   1. Hover over the **Companies** tab and choose **Add Company Source**
   
   2. Select **Fetch from URL**
   
   3. Paste the URL of a business into the **Company page URL**
   
   4. Press **Fetch page and save HTML**.
      
      ![](assets/2026-10-21-12-39-20-image.png)

2. HTML files (Fast because you do a lot at once)
   You save a bunch of html files, the tool processes them in the background. Benchmark - 20 pages a minute
   
   1. Find the page you want to use for Lead extraction
   
   2. Press ctrl+s and select the ```<lead data folder>\ingest\incoming``` as destination
   
   3. Press enter to save
   
   4. Now every time you find a new page you just press ctrl+s and enter - all files will go into ingestion (you are limited by how fast your fingers move)
   
   5. The tool will process the files and add
      Demo:
      
      ![](assets/2026-10-21-12-57-45-10918%20%20vivaldi%20%20x%20%20October_21%20%2012.56.gif)

3. You can view page source and copy paste the text manually into the app
   
      ![](assets/2026-10-21-13-00-24-image.png)
* Filesystem events trigger source preparation as files arrive; a two-second fallback scan catches missed events and network-folder changes. HTML is parsed into `LeadData/ingest/parsed` independently of AI processing, then waits there for the extraction worker. The worker sends no more than 40 model requests per minute.
4. Add a record manually (Who has time for that, really?) — hover over **Companies** and choose **Create Company Manually**.
   ![](assets/2026-11-19-13-48-39-image.png)

<!-- Screenshot: Companies and Add a source tabs -->

<!-- Screenshot: original HTML beside its parsed TXT file -->

### 2. Find and review extracted companies

1. Open **Companies** to browse the company list. Use the search field to find a company, contact, email, or phone.

2. Click a company name to open its details.

3. Review and edit company fields, contacts, social accounts, opening hours, and notes. Contacts are individual rows with a name, role, emails, and phones. Social accounts pair a platform name with a profile URL.

4. Click **Save company changes** after editing company information.
   
   ![](assets/2026-10-21-13-03-17-image.png)

5. Use the follow-up controls to update status, rating, last-contacted date, and next follow-up date. Add follow-up notes as separate entries; edit or delete an individual note with its controls.
   
      ![](assets/2026-10-21-13-04-17-image.png)

6. Use **Copy as JSON** when you explicitly want a copy of the current company record in your clipboard and use it in some other tool

7. Use **Archive** on a company record to hide it from the default company list. Archived companies remain available for duplicate matching when new sources are processed. Expand **Advanced search** and turn on **Show archived** to find or restore one.

8. Use **Delete company** to permanently remove a company record (and its CRM data). Confirm once in a dialog — this cannot be undone, so archive instead if you just want it out of the way.

<!-- Screenshot: company details and follow-up controls -->

#### Pro tips:

- it is faster to save a bunch of html files and then copy them to your destination folder. This way you can separate tasks: open pages, save them, copy them. Benchamark - I got leads saved on ~50 site (90 pages) in about 5 minutes.
- HTML as a source is better than getting the page content with Ctrl+a. The HTML will include links to socials
- If the business has a separate page for business hours, save it too. The tool merges all data under the same business so you can have multiple pages to enrich a single entry.

<!-- Screenshot: category and subcategory manager -->

### 3. Manage contacts

The **Contacts** tab tracks people separately from companies — useful for leads you meet outside a company page, like a forum post or a social media DM. Click the **Name**, **Status**, or **Next follow-up** column headers in the contacts table to sort by that column; click the same header again to reverse the direction.

1. Open **Contacts** and click **New contact**.

2. Fill in the fields by hand, or use the **Extract with AI** panel: paste a public profile URL (the app fetches it the same way it fetches a company source) or paste raw text (e.g. OCR'd from a screenshot, or a copied conversation) and press **Extract**. The AI fills in first/last name, emails, phones, websites, profile URLs, and a short general-info note — review the draft and press **Save** to keep it.

3. Each of **Profile URLs**, **Websites**, **Emails**, and **Phones** supports multiple values. One field is shown by default; press **+** to add another, or **×** to remove one.

4. To add more information to a contact later — a new website you found, a topic from a DM — paste it into **Outreach history** and press **Add history entry**. This logs the raw text as a timestamped entry *and* asks the AI to catalog any new emails, websites, URLs, or topics straight into the contact's fields. If the AI endpoint is unreachable, the entry is still logged; nothing is lost, you can add the details by hand later.

5. Don't want to wait for each AI pass? Press **Add to queue** instead of **Extract into fields** / **Add history entry**.
   - On a **new** contact, this saves it immediately — with a placeholder "⏳ Processing…" name if you haven't typed one — and queues the AI extraction to fill in the name and other fields in the background. You land on that same contact (not back in the list), where the **Outreach history** box's own **Add to queue** button lets you keep pasting more sources into it, one after another, without ever waiting.
   - On an **existing** contact, the outreach entry is logged immediately and AI cataloging runs in the background. Either way you stay put.
   A ⏳ button appears in the top-right of the header whenever something is still queued or needs attention — click it to see what's processing, open any of those contacts directly, or dismiss a failed one. If you're still viewing an affected contact when its job finishes, its fields refresh automatically.
   You can press **Save** even before a name has come in, as long as something is still queued for it — it's only rejected if there's no name *and* nothing queued to supply one. **Save** keeps you on the contact so you can keep pasting more sources; **Save and go back** does the same save and then returns you to the contacts list.

6. Use **Contact Notes** to keep a running, dated log of calls and touches with a contact — the same chronological, editable note log used on companies. Add a note, or edit/delete an existing one in place.

7. If the AI spots a shared connection in text you pasted — a phrase like "mutual friend", "we both know X", or "introduced by X" — a **Mutual Friends** panel appears automatically at the top of the contact, listing the names it found. It only shows up when something was actually found; there's nothing to fill in by hand.

8. Use **Delete contact** to permanently remove a contact record. You must confirm once in a dialog — there's no "type the name" step, since deleting is already a deliberate, two-click action.

9. **Backfill categories**, under **Settings → Contact categories**, re-checks every contact that already has notes or outreach history but no category yet — the AI re-reads that existing text and maps it into your category taxonomy, without you pasting anything new. It skips contacts that already have a category, and contacts with no stored text to work from. It's meant as a one-off cleanup rather than something you'll reach for often — ordinary category mapping now happens automatically as new sources come in (see step 4 and 5 above), including filling in a category that's still missing when it's first discovered.

## More detail

See [detailed procedures, merging behavior, the UK publisher example, and data/log details](REFERENCE.md).

## macOS and Linux

- [macOS package and setup](docs/MACOS.md)
- [Linux package and setup](docs/LINUX.md)

## Deploying this online

Everything above assumes local or LAN use, with no login. To host it somewhere reachable from
the internet — login, where to put your AI API key, Docker, automatic HTTPS, your domain, and
automated backups — see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).
