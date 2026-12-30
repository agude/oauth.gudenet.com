# oauth.gudenet.com

The public OAuth client files of my apps that sign in to Bluesky, served by
GitHub Pages at `https://oauth.gudenet.com`. Bluesky fetches an app's file at
each sign-in to learn who asks and where to send the answer.

| File | App | Purpose |
| --- | --- | --- |
| [`bluesky-blocker/sign-in.json`](site/bluesky-blocker/sign-in.json) | [bluesky-blocker](https://github.com/agude/bluesky-blocker) | Signs in to the website |
| [`bluesky-blocker/connect.json`](site/bluesky-blocker/connect.json) | bluesky-blocker | Connects the account that blocks |

## Rules

- Everything in `site/` is public. A client file holds only the public half of
  a key.
- A file's address is the identity of its app. If you move or delete a file,
  everybody has to connect to the app again.
- `client_id` is the file's own address. Bluesky must get it with the status
  200, the type `application/json`, and no redirect.

`just check-site` checks the address in each file and refuses private keys. CI
publishes nothing that fails it.

## Add or change a file

1. Put the file in `site/<app>/`. For bluesky-blocker, print it with
   `bluesky-blocker client-metadata`, or with `client-metadata --connect` where
   the worker runs.
2. Run `just check`, commit, and push to `main`. CI publishes `site/`.
3. Run `just check-live` to compare the published files with this repository.

## Hosting

GitHub Pages deploys from the workflow, so the custom domain is a setting of the
repository and not a `CNAME` file. In Cloudflare, `oauth.gudenet.com` is a
`CNAME` record to `agude.github.io`. It must be "DNS only": behind Cloudflare's
proxy, GitHub cannot renew the certificate.

## Development

Requires [uv](https://docs.astral.sh/uv/) 0.13 or newer and [just](https://just.systems/).

```sh
just sync           # Install the locked development environment.
just hooks-install  # Install the pre-commit hook, which runs `just lint`.
just check          # Run every check that CI runs.
```

## License

[CC0 1.0 Universal](LICENSE.md)
