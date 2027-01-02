# stylegan3-fashion-hitl

***Optional preparation:*** </br>
• Create venv </br>
• then cd to your venv </br>

	0.	source ../venv/bin/activate

***What you need to do to start:*** 

    1.	cd to flask-server folder
	2.	flask run
	4.	a second terminal 
	5.	cd to client folder
	6.	npm start

***Optional: check if running***

	7.	Check if frontend is visible at port
	8.	See if server is running by console.logs or in another tab.

***Pages***

	/	landing page to select one of the following
	/study	complete user study (consent, questions, tutorial, nine target dresses, own dress, questions)
	/rate	one random target dress of the study
	/free	free exploration with an own description
	/admin	overview, sessions, system state and server log, after login

***Admin page***

The login is set in `flask-server/.env`, see `flask-server/.env.example`. It lasts 30 days per browser and ends when the login in `.env`
changes. After 10 failed logins, nobody can log in for 15 minutes.

* The admin page never deletes or changes session data or logs. Marks ("test", "exclude") and notes are saved in `flask-server/admin-data`.
  The overview leaves marked sessions out. The CSV file contains them, with the columns `mark` and `note`.
* In the CSV file, `iteration` and `image_index` start with 0, as in the file names of the images. The page shows iterations starting with 1.
* A session without activity for 60 minutes counts as abandoned. "Not recorded" means that the end of a task was not saved, as for task 9
  in the user study.
* "Questionnaires missing" means that all dresses are done, but not all questions are answered.
* For deletion requests, a session lists at its end where its data is stored. Delete it there by hand.
* The log files are in `flask-server/logs`.

***Questionnaires***

`/study` shows the questionnaires itself, Qualtrics is not needed. All questions are in `flask-server/questionnaires.json`; restart the
flask-server after a change and increase its `version`.

* `"when"` is `before` or `after` the dresses. Types: `choice`, `choices` (several answers), `slider`, `number`, `text`, `matrix` (one scale
  for several sentences) and `pairs` (opposite words, as in the UEQ). `"optional": true` allows an empty answer.
* The consent form was made with the [Informed Consent Generator](https://sven-mayer.com/informed-consent-generator/). Import
  `flask-server/consent-generator.json` (web) or `consent-generator-prolific.json` there to change it, then copy changed sentences to the
  page `consent` in `questionnaires.json`. `{participants}`, `{minutes}` and `{compensation}` are filled in from the admin page. In a
  `text`, lines that start with "• " become a list, and lines such as "1. Purpose" without a full stop at the end a heading.
* `"draft": true` shows a warning on the consent form and keeps all studies on Prolific closed. Remove it when the text is approved and
  no `[placeholder]` is left.
* A line in `text` can have one version for `web` and one for `prolific`, and `"only": "prolific"` shows an item only there.
* The raw answers are in `task-data/<session>/questionnaire_<page>.json`. Before the consent, the server saves no data of a participant,
  only the empty session. Sending a page again keeps the earlier answers, the last ones count.
* The sessions of the user study in 2025 have their answers from Qualtrics, with `"source": "Qualtrics"` in `study.json` and the version
  `qualtrics-2025`. Their consent form does not allow to publish the data (`"confidential": true`). Qualtrics only saved when the whole
  survey ended, so all pages have this time. The original files are in `flask-server/admin-data/user-study-2025`.
* The admin page shows the answers of a session and has a CSV file with one row per participant, with the codes and column names of the
  Qualtrics export of the user study.

***Studies***

The admin page, tab "Studies", has the settings: number of participants and duration (both only for the consent form), latent space,
open or closed. The first card is for visitors of the website, who open `/study`: no Prolific ID, no compensation. For a study on Prolific:

1. Add the study there: name, compensation (shown in the consent form) and the completion link from Prolific.
2. Copy its link into Prolific: `/study?study=<name>&PROLIFIC_PID={{%PROLIFIC_PID%}}`
3. Close the study there when it is over. Participants who have started can still finish.

The Prolific ID is filled in from the link, and the last page has a button back to Prolific. A link with an unknown name or of a closed study
shows an error and starts no session. Participants who stop early get no completion link: find them by their Prolific ID in the tab "Sessions"
and pay them in Prolific.

Changes apply at once, but a session keeps the settings it started with, in `task-data/<session>/study.json`. The latent space cannot change
after the first consent; sessions marked as "test" or "exclude" do not count. Both CSV files have the column `study`. The settings are in
`flask-server/admin-data/studies.json`, not in Git, as they have the completion code.

***Generator***

The gen-server only answers calls with its key. Make one with `openssl rand -hex 32` and set it as `GEN_SERVER_KEY` in `flask-server/.env`
and `gen-server/.env`, in this order. Both servers read it again for every call.

Other computers use the generator through the flask-server of the web server, `/api/generator`. In `flask-server/.env` on your computer:

	GEN_SERVER_URL=https://genfashioneeg.medien.ifi.lmu.de/api/generator
	GEN_SERVER_USER=	login of the admin page of the web server
	GEN_SERVER_PASSWORD=

* `python example_generate.py dress.png` tests it. In your own scripts, use `get` and `post` of `generator.py`, with the routes of `gen-server/app.py`.
* Allowed are the status, `/load_model` with the model of the study, `/generate` and `/map`, one call at a time. While a study on Prolific is
  open, all except the status are refused.
* 10 calls with a wrong login block the admin login for 15 minutes.
* Complete local copy: `flask run --port 5001` in `flask-server` and `npm start` in `client`. It saves only on your computer. The port is 5001,
  because macOS uses 5000 itself.

***Versions***

Client, flask-server and gen-server each have a version such as `0.2.0+08552df`: a number and the Git commit. Increase the number with every
change, in `client/package.json`, `flask-server/version.py` and `gen-server/version.py`. All three are saved with every iteration.

***Latent space***

The link to any page sets the latent space for a session, it cannot change during a session:

	?space=z	as in the user study
	?space=w	optimization in w-space

Without it, `/study` uses the setting from the admin page and the other pages use z. Studies on Prolific always use their setting.

Always update flask-server and gen-server together. The flask-server of the user study (tag `user-study`) sends vectors
that a newer gen-server would read as w. To repeat the study setup, use the current version of both with `?space=z`.

***Stop Server***: 
pkill -f "flask run"


Note:
*During the development of this project, GitHub Copilot was partially used as a supporting tool to increase efficiency and evaluate alternative implementation proposals. All adopted code parts were understood, tested and suit the context. License compliance was double checked with FOSSA.*
