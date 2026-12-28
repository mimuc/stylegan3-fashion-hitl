# Client

React client, built with [Vite](https://vite.dev). Needs Node 22.12 or newer.

    npm ci           install the packages of package-lock.json
    npm start        development version on http://localhost:3000
    npm run build    finished website in the folder build

On a server, serve the folder `build` and return `index.html` for unknown paths such as `/study`, for example with
`pm2 serve build 3000 --name client --spa`. Run `npm run build` again after every change.
