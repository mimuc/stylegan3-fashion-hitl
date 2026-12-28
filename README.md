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
