# Vegano sapiens

URL: [https://veganosapiens.com](https://veganosapiens.com)

A fast, personal handmade vegan recipe website.

We use it quite often to cook our favourite recipes again and again.

## Adding a recipe

1. Copy an existing recipe from `recetas/` and edit it (title, description, `og:` tags and canonical URL included)
2. Add it to the list in `index.html` (alphabetical order inside its category)
3. Add its URL to `sitemap.xml`
4. If it has a picture, create it with `tools/recipe_image.py photo.jpg recetas/<category>/<recipe>.html` (needs [Pillow](https://pypi.org/project/pillow/)) and paste the HTML it prints
5. Run `tools/lint.py`, it checks all of the above plus units, common typos, links and metadata

## Nginx config

This is `/etc/nginx/sites-available/veganosapiens` on the server (nginx 1.24). From nginx 1.25.1 on, `http2` is its own directive (`http2 on;`) instead of a parameter of `listen`.

```
server {
    listen 80;
    server_name veganosapiens.com www.veganosapiens.com;
    return 301 https://veganosapiens.com$request_uri;
}

server {
    listen 443 ssl http2;
    server_name www.veganosapiens.com;
    return 301 https://veganosapiens.com$request_uri;

    # SSL certificates
    ssl_certificate /etc/letsencrypt/live/veganosapiens.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/veganosapiens.com/privkey.pem;

    include /etc/letsencrypt/options-ssl-nginx.conf; # managed by Certbot
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;   # managed by Certbot
}

server {
    listen 443 ssl http2 default_server;
    server_name veganosapiens.com;

    # HTML, CSS and JS are always revalidated
    add_header Cache-Control "no-cache";
    add_header X-Debug-Server veganosapiens;

    # Do not serve the repo internals (.git, READMEs, the favicon source)
    location ~ (/\.(?!well-known)|\.md$|favicon-inkscape\.svg$) {
        return 404;
    }

    # Pictures and sounds rarely change, the browser can keep them for a week
    # (add_header is not inherited by a location that has its own, so we repeat it)
    location ~ ^/(img|media)/ {
        add_header Cache-Control "public, max-age=604800";
        add_header X-Debug-Server veganosapiens;
    }

    error_page 404 /404.html;

    # Renamed recipes
    location = /recetas/carnes/raskanganizas.html {
        return 301 /recetas/carnes/raskalganizas.html;
    }

    # Enable sendfile (should be faster)
    sendfile on;
    sendfile_max_chunk 1m;

    # TCP optimizations
    tcp_nopush on;
    tcp_nodelay on;

    # Text compression
    gzip on;
    gzip_types
            text/css
            text/javascript
            application/javascript
            text/xml
            application/xml
            image/svg+xml;

    root /var/www/veganosapiens;
    index index.html;

    ssl_certificate /etc/letsencrypt/live/veganosapiens.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/veganosapiens.com/privkey.pem;

    include /etc/letsencrypt/options-ssl-nginx.conf; # managed by Certbot
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem; # managed by Certbot
}
```

## License

Copyright 2023 Pablo Jiménez Mateo

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
