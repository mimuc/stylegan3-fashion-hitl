const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function (app) {
    app.use(
        '/members',
        createProxyMiddleware({
            target: 'https://genfashioneeg.medien.ifi.lmu.de/api',
            changeOrigin: true,
        })
    );

    app.use(
        '/ratings',
        createProxyMiddleware({
            target: 'https://genfashioneeg.medien.ifi.lmu.de/api',
            changeOrigin: true,
        })
    );
};