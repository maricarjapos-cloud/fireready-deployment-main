# FireReady User Manual

> **Safety notice:** FireReady is not a fire alarm, real-time emergency service, certified evacuation-routing tool or BFP approval. During emergencies, follow posted instructions and official responders. Never rely on an unverified online guide.

## 1. What you need

- A modern web browser (for example, Chrome) and a connection to the FireReady server.
- **Online class demonstration:** https://fireready-class-demo.onrender.com/ (the free server may take up to a minute to wake up).
- **Local version:** open http://127.0.0.1:8000 on the computer running FireReady. This is not a public link.
- The administrator account is created with the command in [README.md](README.md). Do not share administrator credentials.

## 2. For students

1. Open the FireReady homepage. Select **Browse available guides** or scroll to the boarding-house information guides section.
2. If a guide is listed, open it. If no guides are published, the site says that none are available.
3. If a guide shows **NOT VERIFIED** or **No verified building guide available**, stop. Do not use it as building instructions.
4. For an approved guide, read the written instructions and contacts. Follow the building’s posted safety signs and authorized instructions first.
5. Optional: select **Listen to guide** to hear the text; if audio is not supported, read the text. A map marker is a reference point only, not an escape route. Use **Print guide** only with the owner’s permission.
6. To take the knowledge check, select **Knowledge check**, answer all three questions and select **Submit anonymous answers**. Select **Try again** to repeat. Scores are stored without names.

## 3. For the administrator

1. Open **Admin** or `/admin/login` and sign in.
2. On the information dashboard, review the knowledge-check attempt count and average score. These can include practice attempts.
3. Under **New boarding-house guide**, enter a display name and select **Create private draft**.
4. Open **Edit and verify** for the record. Enter only fictional text for demonstrations. Leave the permission and publish boxes unchecked unless approval was actually obtained, then select **Save changes**. The version number increases and the record stays unverified.
5. Publish a real guide only after the owner or caretaker gives written permission and reviews the content. Enter the approved guide, contacts, reviewer name and optional approved coordinates, check the confirmation and publish boxes, and save. Then check the public page, QR code, API and optional map and audio. Editing a published guide requires approval again.
6. Select **Log out** when finished.

## 4. Common problems

| Problem | What to do |
| --- | --- |
| Website does not open | Check that the server is running (local) or wait for the Render service to wake up. |
| Sign-in fails | Check the username and password. After 7 failed attempts, wait 15 minutes. |
| “401 Administrator sign-in required” | Sign in as an authorized administrator. |
| No verified guide available / API 409 / QR 404 | The guide is unpublished. Do not bypass this or publish unapproved information. |
| Map or speech unavailable | Use the written guide and on-site instructions. |
| Knowledge check will not submit | Answer all questions. If the form token expired, refresh the page and try again. |
