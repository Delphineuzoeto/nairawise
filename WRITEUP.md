# NairaWise — Local Scam Detection for Nigeria

*Built by [@Delphine5012](https://x.com/Delphine5012). Powered by Gemma 4 E2B via Ollama.*

*Demo video:  (https://youtu.be/NND5EU1IwK0)* &nbsp;&nbsp;|&nbsp;&nbsp; *Code: (https://github.com/Delphineuzoeto/nairawise)*

---

## Summary

NairaWise is a local-first scam detector built for the messages Nigerians actually receive. It analyzes pasted text or uploaded screenshots, flags both financial scams and physical safety threats, and runs fully offline on a CPU-only laptop using Gemma 4 E2B via Ollama.

On a 40-sample Nigerian evaluation set built from real scam captures and documented local patterns, NairaWise reaches **90% overall verdict accuracy**, with **100% detection on financial scams and physical safety threats** — the two categories where missing a scam can cost someone money, safety, or their life.

---

## 1. Why this exists

NairaWise was built after a job interview in Nigeria almost got me kidnapped.

I walked for hours looking for an address that did not exist. When the recruiter finally called, what he actually wanted was for me to come meet him alone at a place he would send by message. I went home instead.

That experience is not unusual here. Nigerians fall for scams every day, not because we are foolish, but because desperation has become rational. A job-seeker may go to a strange “physical interview” because they cannot afford to lose an opportunity. Someone may rush into an investment because the sender claims they already withdrew hundreds of thousands of naira. People I love have been victims of this. NairaWise is for them.

Nigeria’s scam landscape has two major shapes:

- **Financial scams:** Ponzi schemes, task-and-deposit scams, fake job fees, fake loans, BVN/NIN phishing, fake giveaways, and investment groups promising impossible returns.
- **Physical safety threats:** fake interviews in remote offices, “staff bus” pickups at junctions, modeling or hotel interview traps, fake delivery collections, and messages that lure someone to meet alone.

Financial scams steal money. Physical scams can take your life.

Generic scam detectors often miss this context. They are usually tuned for US patterns like IRS calls, gift cards, or Western Union romance scams. But a Nigerian scam message may mention GTBank shortcodes, BVN, WhatsApp groups, Pidgin phrases like *“I don withdraw 800k”*, or a “staff bus at Berger.” These are not edge cases here. They are the real signals.

NairaWise is built for the messages on a Nigerian phone, including screenshots, because that is how many people share suspicious WhatsApp and SMS messages.

The tool runs entirely on the user’s own device. No API calls. No data leaves the machine. That is not just a privacy feature. It is what makes the tool affordable and usable for the people most at risk.

---

## 2. What it does

NairaWise accepts a suspicious message in two ways:

1. Paste the text.
2. Upload a screenshot.

For screenshots, the app runs OCR, shows the extracted text, and lets the user correct mistakes before analysis. The text is then analyzed by a locally running Gemma 4 E2B model.

The model returns five structured fields:

- **Verdict:** scam, likely safe, or unclear
- **Type:** financial, safety, social engineering, or none
- **Confidence:** high, medium, or low
- **Why:** a plain-language explanation of the red flags
- **What to do:** immediate next steps

![Home screen](screenshots/01_home.png)
*The home screen. Paste text or upload a screenshot.*

![Scam result](screenshots/04_analysis_scam.png)
*A scam verdict with the threat type and concrete next steps.*

![OCR upload mode](screenshots/08_upload_analysis.png)
*Screenshot upload with editable OCR text before analysis.*

The output is designed for non-technical users: an elderly parent, a job-seeker, a student, a small business owner, or anyone who may not know what “social engineering” means. The most important section is always action-first: *do not send money, do not share your OTP, do not go to that address, block this number.*

---

## 3. Hardware constraint as design

NairaWise was built on an HP EliteBook 840 G6 with 15GB RAM, Intel UHD 620 graphics, and no real GPU. This was not just a development limitation. It was the target.

A scam detector for Nigerians cannot assume fast internet, paid API quotas, cloud GPUs, or expensive phones. The people most exposed to these scams are often using ordinary laptops or mid-range phones. Every technical choice was made with that reality in mind.

That is why NairaWise uses **Gemma 4 E2B**, not E4B. The larger model has stronger reasoning, but it does not fit comfortably on the hardware available. E2B runs locally with enough headroom to keep the app usable.

The cost is speed. On CPU, inference averages about **96 seconds per message**. The UI is honest about that: *“Analyzing... this takes about 1-2 minutes on local hardware. Please wait.”*

For a tool whose alternative may be “send 50,000 naira and hope” or “go to that interview alone,” waiting 90 seconds is an acceptable trade-off.

---

## 4. The eval set

The first attempt at evaluation used scraped Reddit posts from Nigerian scam discussions. After collecting 381 posts and filtering 100 candidates, the problem became clear: Reddit posts are usually stories about scams, not the scam messages themselves.

A victim does not paste a long Reddit story into NairaWise. They paste something like:

> “Send 50k, get 200k in 14 days. Slot dey close.”

So the eval set pivoted to the actual message format NairaWise needed to understand.

The final evaluation set contains **40 examples**:

- **8 real samples** from actual events, including WhatsApp task scams, fake recruitment patterns, and safety-threat messages.
- **32 seed samples** based on documented Nigerian scam patterns, including MMM, CBEX, BVN phishing, fake bank alerts, and physical safety lures.

Each sample includes a message, source provenance, gold verdict, and scam type.

Class distribution:

| Class | Count |
|---|---:|
| Financial scams | 13 |
| Safety threats | 11 |
| Social engineering scams | 8 |
| Likely safe messages | 8 |

The likely-safe class matters because a useful detector cannot simply call everything suspicious a scam. It needs to catch danger without becoming uselessly paranoid.

---

## 5. Results

NairaWise’s production prompt, `system_v2.txt`, achieves:

| Metric | Result |
|---|---:|
| Overall verdict accuracy | **36/40 = 90.0%** |
| Financial scams | **13/13 = 100%** |
| Safety threats | **11/11 = 100%** |
| Social engineering | 7/8 = 87.5% |
| Likely safe messages | 5/8 = 62.5% |
| Real samples | 7/8 = 87.5% |
| Seed samples | 29/32 = 90.6% |

All four failures are false positives on likely-safe messages, including real OTPs, delivery notifications, and a church meeting announcement. This reflects the project’s safety-first design.

The prompt explicitly tells the model to be cautious around physical safety threats:

> “The cost of a wrong ‘legit’ call on a safety threat can be catastrophic. The cost of a wrong ‘scam’ call is only inconvenience.”

A second prompt, `system_v3.txt`, was tested with an added limitations field. It reached the same overall accuracy, but lost one safety case to an “unclear” hedge. NairaWise uses v2 because safety threats are the highest-stakes category.

![Likely safe result](screenshots/05_analyisis_legit.png)
*A likely-safe bank alert, with a caveat to verify with the bank if unexpected.*

---

## 6. Field stories

**The near-miss.**  
I once followed a job interview lead that sent me looking for an address that did not exist. After hours in the heat, the recruiter called and tried to redirect me to meet him alone. I went home. That experience is why NairaWise treats physical safety threats as seriously as financial scams.

**The task scam.**  
A family member received a WhatsApp message asking her to deposit 2,000 naira to “buy a product,” earn 250 naira daily, and withdraw only after reaching 4,000 naira. That is the trap: the user deposits first, waits for a fake balance to grow, and the scammer disappears before withdrawal. NairaWise correctly flags this as a financial scam.

**The Magodo hotel pattern.**  
Some safety scams use respectable locations to lower suspicion. A hotel or estate address can make a fake interview look legitimate. NairaWise does not flag the location alone. It flags the combination: unsolicited recruitment, unusual interview framing, same-day pressure, and instructions that isolate the victim.

These stories are not decoration. They are the reason the tool exists.

---

## 7. Limitations and roadmap

NairaWise is not finished.

Current limitations:

- **It is slow:** CPU inference takes around 90-100 seconds.
- **The eval set is small:** 40 samples is enough to demonstrate the approach, not enough to claim production-grade reliability.
- **It is not fully multilingual:** English and code-mixed Pidgin are tested; Yoruba, Igbo, and Hausa need deeper evaluation.
- **The likely-safe class needs work:** false positives on real OTPs and delivery alerts should be improved through UX prompts like “Were you expecting this?”
- **Deployment is still early:** the hackathon version is a Streamlit app; the long-term target is an Android app with screenshot-share integration.

Roadmap:

1. Grow the real-world eval set to 200+ consented, anonymized samples.
2. Add Yoruba, Igbo, Hausa, and stronger Pidgin support.
3. Build an Android version with local inference and WhatsApp screenshot sharing.
4. Open the prompt and eval set so Nigerian developers can improve it together.

---

## 8. Closing

NairaWise is a small tool with a specific job: help a Nigerian decide, before it is too late, whether the message on their screen is a trap.

It is built by a Nigerian, for Nigerians, on ordinary hardware, against scams collected from real community experience. Its advantage is not model size or polish. Its advantage is context: knowing what these scams look like before they become obvious.

The next Ponzi is already being branded. The next fake interview is already being scheduled. NairaWise is one attempt to put a warning in someone’s hand before they send the money, share the OTP, or board the bus.

---

*Built by [@Delphine5012](https://x.com/Delphine5012). Code at https://github.com/Delphineuzoeto/nairawise. Demo at (https://youtu.be/NND5EU1IwK0). Submitted to the Gemma 4 Good Hackathon, May 2026.*
