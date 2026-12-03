# Nova user guide

**Apply anywhere. Nova remembers everything.**

Nova keeps a record of every job you apply to: the role, company, location, pay, full job description, link and
**the resume you sent**. A small Chrome extension records each application for you while you apply, so you don't
have to type anything. Your Nova dashboard then shows what you applied to today, this week and overall.

This guide covers everything from creating your account to fixing problems. If you're stuck, jump to
[Troubleshooting](#troubleshooting). Mac users: see
[Setting up on a Mac](#setting-up-on-a-mac-step-by-step) for a full walkthrough.

---

## Quick start (5 minutes)

1. **Sign up** on your Nova website and fill in your profile, including your resume(s).
2. **Install the extension:** on the **Profile** page, click **Download the extension**, unzip it, and load it in
   Chrome (step-by-step below).
3. **Connect it:** click **Get a connection code** on the Profile page, copy the code, click the Nova icon in Chrome
   and paste it.
4. **Apply for jobs as you normally do.** After each application you'll see *"✓ Application recorded"* in the
   bottom-right corner of the page, and it appears on your dashboard.

---

## Setting up on a Mac (step by step)

Using a Mac? This section walks through **every click**, from installing Chrome to the end-of-day reminder. It takes
about ten minutes the first time. (On Windows, follow sections 2 to 4 below.)

### Before you start

- **A recent macOS** (12 Monterey or later) and **Google Chrome**. Microsoft Edge and Brave for Mac work too.
- **Safari:** you can open and use your Nova website in Safari, but the extension that records applications runs
  only in Chrome, Edge or Brave. Apply for jobs in Chrome so they're recorded.
- **Mac keys:** where Windows uses **Ctrl**, a Mac uses **⌘ Command**.

| To do this | Press on a Mac |
|---|---|
| Copy / paste | **⌘ C** / **⌘ V** |
| Jump to Chrome's address bar | **⌘ L** |
| Open your Downloads folder in Finder | **⌥ Option ⌘ L** |
| Open your Home folder in Finder | **⇧ Shift ⌘ H** |
| Type a folder's path in an Open window | **⇧ Shift ⌘ G** |
| Search your Mac (Spotlight) | **⌘ Space** |
| Quit an app completely | **⌘ Q** |

### Step 1. Install Google Chrome (skip if you already have it)

1. Open **Safari**, go to **google.com/chrome** and click **Download Chrome**. If it asks which Mac you have,
   choose **Mac with Apple chip** or **Mac with Intel chip**. (Not sure? Apple menu  → **About This Mac** shows
   *Chip* or *Processor*.)
2. Open your **Downloads** (the folder in the Dock, or **⌥ ⌘ L** in Finder) and double-click **googlechrome.dmg**.
3. In the window that opens, **drag the Chrome icon onto the Applications folder**.
4. Open **Launchpad** (or the **Applications** folder) and click **Google Chrome**. If macOS asks *"Google Chrome is
   an app downloaded from the internet. Are you sure you want to open it?"*, click **Open**.
5. To keep Chrome handy, right-click its icon in the Dock and choose **Options → Keep in Dock**.
6. Tidy up: in a Finder window's sidebar, click the **eject ⏏** button next to **Google Chrome**, then move
   `googlechrome.dmg` to the Bin.

![Mac: drag Google Chrome onto the Applications folder](app/static/guide/mac-install-chrome.svg)

### Step 2. Sign up for Nova in Chrome

Open your Nova link **in Chrome**, click **Sign up**, and fill in your profile as described in sections 2 and 3.
Upload your resume from Finder: click **Choose files** and pick it from **Documents** or **Downloads**.

### Step 3. Download and unzip the extension

1. On Nova's **Profile** page, click **Download the extension**. Chrome saves `nova-extension.zip` to **Downloads**.
2. Open **Downloads** (**⌥ ⌘ L** in Finder) and **double-click `nova-extension.zip`**. macOS unzips it and a folder
   called **`nova-extension`** appears next to it.

![Mac: double-click nova-extension.zip to unzip it](app/static/guide/unzip-mac.svg)

> If you see **`nova-extension 2`**, you unzipped it twice. Keep one folder and move the other to the Bin.

### Step 4. Move the folder to Documents

Chrome loads the extension from this folder every time it starts, so it needs a permanent home.

1. In the Finder window showing Downloads, hold **⌘ Command** and **drag the `nova-extension` folder onto
   Documents** in the sidebar. (Holding ⌘ moves it instead of copying it.)
2. Move `nova-extension.zip` to the Bin. You don't need it any more.

![Mac: in Finder, drag the nova-extension folder from Downloads onto Documents](app/static/guide/mac-move-folder.svg)

> **Using iCloud for Desktop & Documents?** If **Optimise Mac Storage** is on, macOS can remove files in Documents
> from your Mac to save space, and the extension then stops working. Check in **System Settings → [your name] →
> iCloud → iCloud Drive**. If **Desktop & Documents Folders** is on, put `nova-extension` in your **Home** folder
> instead (**⇧ ⌘ H** in Finder).

### Step 5. Load the extension into Chrome

1. In Chrome press **⌘ L**, type `chrome://extensions` and press **Return**.
2. Turn on **Developer mode** (the switch in the top-right corner).
3. Click **Load unpacked**. A Finder window opens.
4. Click **Documents** in its sidebar (or press **⇧ ⌘ G**, type `~/Documents` and press **Return**), **click once
   on `nova-extension`**, then click **Select**.
5. **Nova – Application Recorder** appears in the list. Leave its switch on.

| Developer mode and Load unpacked | Choose the folder |
|---|---|
| ![Mac: turn on Developer mode, then click Load unpacked](app/static/guide/extensions-mac.svg) | ![Mac: select the nova-extension folder and click Select](app/static/guide/select-folder-mac.svg) |

### Step 6. Pin Nova to the toolbar

Click the **puzzle-piece icon** 🧩 next to the address bar, then the **pin** 📌 next to **Nova**.

![Mac: click the puzzle icon, then the pin next to Nova](app/static/guide/pin-mac.svg)

### Step 7. Connect it to your account

1. On Nova's **Profile** page, click **Get a connection code**, then **Copy**.
2. Click the **Nova icon** in Chrome's toolbar, click in the box, press **⌘ V** to paste, and click **Connect**.
3. The popup shows **Applied today 0 / your goal**. From now on, applications you submit in Chrome are recorded.

![Get a connection code on the Profile page, copy it, paste it into the Nova extension and click Connect](app/static/guide/connect.svg)

### Step 8. Let Chrome show the reminder

The end-of-day to-do reminder is a Mac notification from Chrome, so macOS has to allow it.

1. The first time, macOS may show *"Google Chrome" would like to send you notifications*. Click **Allow** (or
   **Options → Allow**).
2. Then check: Apple menu  → **System Settings → Notifications → Google Chrome**. Turn on **Allow notifications**
   and choose **Alerts**, so the reminder stays on screen until you click it.
3. Make sure **Focus** (Do Not Disturb) is off at your reminder time, or add Chrome to the apps allowed during Focus.

![Mac: System Settings, Notifications, Google Chrome: allow notifications and choose Alerts](app/static/guide/mac-notifications.svg)

### Step 9. Keep Chrome running

On a Mac, closing Chrome's last window with the red **●** button **doesn't quit Chrome**. It keeps running (you'll
see a dot under its Dock icon), and the reminder can still appear. **⌘ Q** quits Chrome completely, and then no
reminder shows until you open it again.

- In Chrome, open `chrome://settings/system` and turn on **Continue running background apps when Google Chrome is
  closed**.
- Optional: to open Chrome automatically when you log in, go to **System Settings → General → Login Items** and add
  **Google Chrome** with the **+** button.

![Mac: keep Chrome running in the background so the end-of-day reminder can appear](app/static/guide/mac-chrome-running.svg)

### Step 10. Optional: match your Mac's light or dark look

Nova can follow your Mac's appearance. On Nova's **Profile → Appearance**, pick **💻 Match my computer**. When you
switch your Mac between Light and Dark (**System Settings → Appearance**), Nova switches too.

### Mac troubleshooting

**"Load unpacked" opened a window but I can't find the folder.**
Press **⇧ ⌘ G**, type `~/Documents/nova-extension` (or `~/nova-extension` if you used your Home folder), press
**Return**, then click **Select**.

**The Select button is greyed out.**
You clicked a file inside the folder (such as `manifest.json`). Click the `nova-extension` **folder** itself, then
**Select**.

**I downloaded with Safari and there's no zip file.**
Safari may unzip downloads by itself. If a `nova-extension` folder is already in Downloads, use that one.

**The extension stopped working after my Mac freed up space.**
See the iCloud note in Step 4. Move `nova-extension` to your Home folder, then on `chrome://extensions` click
**Remove** on Nova, click **Load unpacked** and choose the folder in its new place. Get a new connection code.

**No reminder at the end of the day.**
Check Steps 8 and 9: notifications allowed with **Alerts**, Focus off, and Chrome still running (not quit with ⌘ Q).

**Can I use Safari for applying?**
You can use your Nova website in Safari, but applications are recorded only in Chrome, Edge or Brave.

---

## 1. What you need

- A **computer** (Windows, Mac, Linux or Chromebook). The extension does not work on phones or tablets.
- **Google Chrome** (Windows or Mac). Microsoft Edge and Brave work too, since they run Chrome extensions. Safari
  and Firefox can open your Nova website, but can't run the extension that records applications.
- The **link to your Nova website**, from whoever shared it with you (for example `https://nova-xxxx.onrender.com`).
- Your resume as a **PDF or Word (.docx)** file, up to 5 MB.

## 2. Create your account

1. Open your Nova link and click **Sign up**.
2. Enter your email and a password (8 to 72 characters). Nova never asks for bank or card details.
3. You'll go straight to **"Welcome! Tell us what you're looking for"**.

> The free site goes to sleep when nobody has used it for a while. If the first page takes about 30 seconds to
> load, that's normal. It's waking up.

## 3. Set up your profile

The profile has seven short steps. Only the role is required, and you can change everything later on the
**Profile** page.

| Step | What to enter | Why it matters |
|---|---|---|
| 1. About you | Your name and experience level | Used to greet you |
| 2. Role | The job title you're targeting, plus job type | Shown on your dashboard |
| 3. Where? | Country, city and whether you're open to remote | Kept with your profile |
| 4. Your skills | Tick the skills you have or type others | Dashboard compares them with what employers ask for |
| 5. Resumes | Upload one or more resumes (PDF/Word) | Skills found in them are added automatically. The first one becomes your **default** |
| 6. Expected pay | Your target salary (yearly or hourly) | For your own reference. "Pay" means salary only |
| 7. Daily goal | How many applications you want to send per day, and the time of your end-of-day reminder | Drives the progress bar, streak and to-do reminder |

Click **Continue**. You'll land on the **Chrome extension** section of your profile, ready for the next step.

**Day or Night mode:** click the 🌙 / ☀️ button at the top of any page to switch. On **Profile → Appearance** you can
also pick **Match my computer**, so Nova follows your Windows or Mac light/dark setting. The choice is remembered on
each computer you use.

## 4. Install the Chrome extension

The extension isn't in the Chrome Web Store, so you install it from a folder. It takes about two minutes and you
only do it once. Each step has a picture for **Windows** and for **Mac**. The step to click is circled in red.

> **On a Mac?** [Setting up on a Mac](#setting-up-on-a-mac-step-by-step) covers the same steps with every Mac click
> and shortcut, plus notifications and iCloud.

### 4a. Download and unzip

1. On the **Profile** page, in the **Chrome extension** section, click **Download the extension**.
   A file called `nova-extension.zip` downloads.
2. **Unzip it:**
    - **Windows:** right-click the file, choose **Extract All…**, then **Extract**.
    - **Mac:** double-click the file.

3. **Move the unzipped `nova-extension` folder somewhere permanent**, for example your Documents folder.
   Chrome loads the extension from this folder every time it starts. If you delete or move the folder later, the
   extension stops working.

| Windows | Mac |
|---|---|
| ![Windows: right-click nova-extension.zip and choose Extract All](app/static/guide/unzip-windows.svg) | ![Mac: double-click nova-extension.zip](app/static/guide/unzip-mac.svg) |

### 4b. Load it into Chrome

1. In Chrome's address bar type `chrome://extensions` and press **Enter**.
   (Edge: `edge://extensions`, Brave: `brave://extensions`.)
2. Turn on **Developer mode** with the switch in the top-right corner. In Edge it's in the left sidebar.
3. Click **Load unpacked**, which appears after turning on Developer mode.
4. Choose the **`nova-extension`** folder (the one containing `manifest.json`) and click **Select Folder**.
5. **Nova – Application Recorder** now appears in your list of extensions.

| Windows | Mac |
|---|---|
| ![Windows: turn on Developer mode, then click Load unpacked](app/static/guide/extensions-windows.svg) | ![Mac: turn on Developer mode, then click Load unpacked](app/static/guide/extensions-mac.svg) |
| ![Windows: select the nova-extension folder and click Select Folder](app/static/guide/select-folder-windows.svg) | ![Mac: select the nova-extension folder and click Select](app/static/guide/select-folder-mac.svg) |

On a Mac the button says **Select** instead of **Select Folder**. Everything else is the same.

### 4c. Pin it to the toolbar

1. Click the **puzzle-piece icon** 🧩 to the right of Chrome's address bar.
2. Click the **pin** 📌 next to **Nova**. The blue Nova briefcase icon now stays in your toolbar.

| Windows | Mac |
|---|---|
| ![Windows: click the puzzle icon, then the pin next to Nova](app/static/guide/pin-windows.svg) | ![Mac: click the puzzle icon, then the pin next to Nova](app/static/guide/pin-mac.svg) |

### 4d. Connect it to your account

1. Back on Nova's **Profile** page, click **Get a connection code**.
2. Click **Copy** next to the code. The code is shown **only once**. If you lose it, click **Get a connection code**
   again for a new one.
3. Click the **Nova icon** in Chrome's toolbar, paste the code in the box and click **Connect**.
4. The popup now shows **Applied today 0 / your goal**. You're done.

![Get a connection code on the Profile page, copy it, paste it into the Nova extension and click Connect](app/static/guide/connect.svg)

This step looks the same on Windows and Mac.

On the Profile page, under **Connected browsers**, you'll see the new connection. Using more than one computer?
Install the extension on each one and get a separate code for each.

## 5. Applying for jobs

### Automatic recording (most of the time)

Just apply the way you always do. Nova works on these sites automatically:

> LinkedIn · Indeed · Workday · Greenhouse · Lever · Ashby · SmartRecruiters · iCIMS · Glassdoor · ZipRecruiter ·
> Wellfound · BambooHR · Workable · Jobvite · Taleo · SuccessFactors · Recruitee · Breezy

What happens:

1. You open a job posting. Nova quietly notes the role, company, location, pay and description.
2. You attach your resume. Nova keeps a copy of **that exact file**, so you'll always know which version you sent.
   Cover letters are skipped.
3. You click **Submit** and the site confirms (for example *"Thank you for applying"* or *"Your application was
   submitted"*).
4. A notice appears in the bottom-right corner: **"✓ Application recorded"**, with the job, the resume and your
   count for today. Click the notice to open the application in Nova.

![The Application recorded notice in the bottom-right corner of a job site](app/static/guide/recorded.svg)

Good to know:

- Nova records an application **only after you actually submit it**. Just looking at a job, or opening a page that
  says you applied weeks ago, records nothing.
- The same job is **never recorded twice**, even if you submit again.
- If you didn't attach a file (for example LinkedIn Easy Apply using a resume saved on LinkedIn), Nova records your
  **default resume**.
- To pause automatic recording, click the Nova icon and untick **Record automatically on job sites**.

### Recording by hand with the extension (any website)

For company career pages and other sites not in the list above, or if no notice appeared:

1. Open the job posting or the application page.
2. Click the **Nova icon** in the toolbar. Nova fills in the role, company and location from the page. Fix anything
   that's wrong.
3. Under **Resume sent**, choose the resume you used.
4. Click **Record as applied**, or **Save for later** if you haven't applied yet. Saved jobs don't count toward your
   daily goal until you apply.

If the job is already in your tracker, the popup says so and shows its status.

### Adding an application without the extension

On the **Applications** page, open **Add an application by hand**, fill in what you know, pick the date and resume,
and click **Add**.

## 6. Your dashboard

You land here every time you log in.

- **Applied today**: today's count against your daily goal, with a progress bar.
- **Last 7 days**, **Day streak** (days in a row you applied to at least one job), **Total applied**,
  **Interviews** and **Response rate** (the share of applications that got an interview, offer or rejection).
- **Applied today** table: every application from today with the time, role, company, location, the
  **resume you sent** (click it to open the file) and the site it came from.
- **Applications per day**: the last 14 days as bars, with a dashed line at your goal. **Click a bar** to see that
  day's applications. Use **Show as table** to see the numbers.
- **Pipeline**: how many applications are Saved, Applied, Interview, Offer or Rejected. Click a row to see them.
- **Needs a follow-up**: applications with no reply after a week.
- **To-do**: your personal checklist (see section 9).
- **Skills employers ask for**: the skills that appear most in the jobs you applied to. Ticked ones are on your
  profile; striped ones are gaps you might want to learn or add.

"Today" uses your own time zone, which is taken from your browser.

## 7. The Applications page

**Today's applications**, plus any jobs you saved but haven't applied to yet. Everything from earlier days is kept
and lives in your **monthly record** (next section).

- To work on an earlier day, **pick a date** at the top (or use **Edit on Applications page** from the monthly record),
  then **Back to today** to return.
- **Filter by status** with the tabs: All, Saved, Applied, Interview, Offer, Rejected.
- **Change a status** from the drop-down on each row, for example when you get an interview.
- Click **Details** (or the role) to open an application, where you can:
    - open the original posting (**Open job posting ↗**) and the **Resume sent**
    - read the **Job description (saved when you applied)**, which is useful if the posting is taken down
    - edit any field, change the resume, add **notes** (recruiter name, salary discussed, next steps), and click
      **Save changes**
    - **Delete** the application
- **Export CSV** downloads everything as a spreadsheet you can open in Excel or Google Sheets.

### Your monthly record

Click **Monthly** at the top (or the **This month** tile on the dashboard). This is your **whole history**: every
application you've ever recorded, month by month.

- Each day shows **how many applications you sent**. The more you applied, the brighter the day. A ★ means you
  reached your daily goal.
- Across the top: the **month's total** (compared with the month before), how many days you applied, how many days
  you hit your goal, your best day, and interviews or offers from that month's applications.
- **Click any day** to open the Applications page filtered to that day.
- **Everything in this month** lists every application in the month, day by day, with the resume sent and its
  status. Click a day's heading to open or close it.
- Use **← / →** or the month picker to look at earlier months. **Month by month** at the bottom lists your total for
  every month since your first application.

Nothing extra to set up: every application is already saved with the day you applied, so past months fill in by
themselves.

## 8. Managing your resumes

On **Profile → Resumes**:

- **Upload resume** to add more versions, for example one per type of role.
- **Make default**: the resume recorded when you don't attach a file.
- Each resume shows how many applications it was sent with. Click a name to open the file.
- **Delete** removes a resume. Applications that used it stay, but no longer show a resume.

Resumes you attach while applying are added to this list automatically. The same file is never stored twice.

## 9. Your to-do list and end-of-day reminder

The **✅ To-do** card on your dashboard holds anything you want to get done, for example *"Follow up with the Acme
recruiter"*, *"Tailor resume for analyst roles"* or *"Apply to 3 jobs on Workday"*.

- **Add** an item: type it in the box and press **Enter** or click **Add**.
- **Tick** the square when it's done. It's crossed out and stays visible for the rest of the day.
- Unfinished items **carry over** to the next day automatically, marked with the day you added them.
- **✕** deletes an item; **Clear finished** removes everything you've ticked off.

**End-of-day reminder:** at the time you choose (6 PM by default), the Nova extension shows a **desktop
notification** listing what's still open on your list, along with how many applications you sent today. Click the
notification to open your dashboard. It comes once a day, and only if something is left to do.

| Windows | Mac |
|---|---|
| ![Windows: the end-of-day reminder appears above the taskbar](app/static/guide/reminder-windows.svg) | ![Mac: the end-of-day reminder appears in the top-right corner](app/static/guide/reminder-mac.svg) |

To change the time or turn the reminder off, go to **Profile → 7. Daily goal → End-of-day reminder**, change the
time (or clear it to turn it off) and click **Save profile**.

> **Not seeing the reminder?** The extension must be installed and connected, and Chrome must be open (a window
> can be minimised). Your computer must also allow notifications from Chrome:
>
> - **Windows:** Settings → System → Notifications → make sure **Notifications** and **Google Chrome** are on, and
>   **Do not disturb** is off.
> - **Mac:** System Settings → Notifications → **Google Chrome** → turn on **Allow notifications** and choose
>   **Alerts** so the reminder stays until you click it. Check that **Focus** is off.

## 10. Inbox updates (Gmail, optional)

If the person running your Nova site has turned on Gmail, you can connect your inbox under
**Profile → Inbox updates → Connect Gmail**.

- Nova only **reads** your email. It can't send, delete or change anything.
- About every 15 minutes, it looks for replies from companies you applied to and moves the application to
  **Interview**, **Offer** or **Rejected**.
- Changes appear at the top of your dashboard under **📬 New from your inbox**, with a red count next to
  **Dashboard** in the menu. Click **Looks right** to accept a change or **Undo** to reverse it.
- **Disconnect Gmail** on the Profile page removes access at any time.

If you don't see **Connect Gmail**, the feature isn't turned on for your site. Everything else works without it.

## 11. Send feedback or report a problem

Click the **💬 Feedback** button in the bottom-right corner of any Nova page.

1. Choose what it is: **🐞 Problem**, **💡 Idea**, **⭐ Review** or **✉️ Other**.
2. Optionally give Nova a **star rating** (1 to 5).
3. Write your message. For a problem, include the job site and what you expected to happen.
4. Click **Send feedback**. It's emailed straight to the people who run your Nova site, who can reply to you by
   email.

---

## Troubleshooting

**I don't see "Load unpacked".**
Turn on **Developer mode** first, using the switch at the top-right of `chrome://extensions`.

**Chrome says "Manifest file is missing or unreadable".**
You picked the wrong folder. Choose the `nova-extension` folder that directly contains `manifest.json`, not the
zip file and not a folder above it. Make sure you unzipped it first.

**The extension disappeared or says it's "corrupted" after restarting Chrome.**
The `nova-extension` folder was moved or deleted. Put it back (or download it again), then click **Load unpacked**
and choose it again. You may need a new connection code.

**Chrome shows a warning about developer-mode extensions.**
This is normal for extensions installed from a folder. Close the message and keep the extension on.

**"That doesn't look like a connection code", "Couldn't connect" or "Not connected".**
The code was cut off when copying, or that connection was disconnected on the Profile page. Click
**Get a connection code** for a new one, click **Copy** (rather than selecting by hand), and paste the whole code.

**"Can't reach Nova".**
The website is probably asleep. Open your Nova link in a tab, wait until the page loads (up to a minute), then try
again. If your site's address changed, download the extension again and get a new code.

**I applied but no notice appeared.**

- Check the Nova icon. If the popup says it isn't connected, reconnect it.
- Check that **Record automatically on job sites** is ticked.
- Some sites don't show a clear "application submitted" message, or the site isn't in the supported list. Click
  the Nova icon and press **Record as applied**. It takes two seconds.
- If you applied inside an embedded form, wait a few seconds after submitting before closing the tab.

**"Nova couldn't record this application".**
The message underneath explains why. Usually the site is waking up (see "Can't reach Nova"). Click the Nova icon
and press **Record as applied** to try again.

**The role, company or location is wrong.**
Job sites change their layouts often. Open the application in Nova (**Applications → Details**), fix the fields
and click **Save changes**. In the popup you can correct them before recording.

**The wrong resume was recorded.**
Open the application, pick the right one under **Resume sent**, and click **Save changes**. To change what's
recorded when you don't attach a file, use **Make default** on the Profile page.

**My count for "today" looks off.**
Nova uses your computer's time zone. Open **Profile** and click **Save profile** once to update it, for example
after travelling.

**It worked yesterday and today it doesn't.**
Open `chrome://extensions` and make sure **Nova** is switched on. Then click its reload ↻ button and refresh
the job site tab.

**The end-of-day reminder never shows up.**
See *Not seeing the reminder?* in section 9. Also check the reminder time under **Profile → End-of-day reminder**.
If you just updated the extension, click its reload ↻ button on `chrome://extensions` once.

**How do I update the extension?**
When the site owner announces a new version, click **Download the extension** again, unzip it, and replace the
contents of your existing `nova-extension` folder. Then click the reload ↻ button on Nova in `chrome://extensions`.
Your connection stays.

**I'm using a new computer.**
Install the extension there (section 4) and get a new connection code. Your applications are stored in your
account, not on the computer, so they're all there.

## Privacy

- Your applications, resumes and notes are visible **only to you**. Friends using the same Nova site can't see them.
- The extension only sends the job you applied to and the resume you attached, and only to your Nova site. It
  doesn't track your browsing.
- Passwords are stored encrypted (hashed). Nova never asks for bank or card details.
- To stop the extension's access, click **Disconnect** under **Connected browsers** on the Profile page, or remove
  the extension from `chrome://extensions`.
- To delete your account and data, ask the person who runs your Nova site.
