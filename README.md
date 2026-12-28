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
	/study	complete user study (tutorial, nine target dresses, own dress)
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
* The log files are in `flask-server/logs`.

***Versions***

Client, flask-server and gen-server each have a version such as `0.2.0+08552df`: a number and the Git commit. Increase the number with every
change, in `client/package.json`, `flask-server/version.py` and `gen-server/version.py`. All three are saved with every iteration.

***Latent space***

The link to any page sets the latent space for a session, it cannot change during a session:

	?space=z	as in the user study (default)
	?space=w	optimization in w-space

Always update flask-server and gen-server together. The flask-server of the user study (tag `user-study`) sends vectors
that a newer gen-server would read as w. To repeat the study setup, use the current version of both with `?space=z`.

***Stop Server***: 
pkill -f "flask run"


Note:
*During the development of this project, GitHub Copilot was partially used as a supporting tool to increase efficiency and evaluate alternative implementation proposals. All adopted code parts were understood, tested and suit the context. License compliance was double checked with FOSSA.*
