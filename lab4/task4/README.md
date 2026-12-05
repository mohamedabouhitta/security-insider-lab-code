# Lab 4, Task 4: containerization

An Nginx container and an Apache container, and a third (client) container that pings both and fetches their web pages.
Docker Compose puts the three on one network, where they find each other by service name.

| Service | Image | Role |
|---|---|---|
| `nginx` | `nginx:1.27-alpine` | web server |
| `apache` | `httpd:2.4-alpine` | web server |
| `client` | `alpine:3.20` | pings and fetches the pages of the two servers |

```bash
./check.sh                  # runs all steps and prints the result (our output: logs/check.log)
PAUSE=1 ./check.sh          # one step at a time (press Enter), to take a screenshot of each step
```

Needs Docker with Compose (Docker Desktop, or Docker Engine with the Compose plugin). The images are downloaded the first time.

What you should see: both servers listed as `Up`, `0% packet loss` for both pings, and the titles `Welcome to nginx!`
and `It works! Apache httpd`.
