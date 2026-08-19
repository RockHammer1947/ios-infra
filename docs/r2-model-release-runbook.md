# R2 model release runbook

This runbook publishes the English MeloTTS payload described by
`RemoteModels/melo-en-fp32-v1.json`. It never places an R2 credential in the
repository or either mobile app.

## One-time Cloudflare setup

1. Create a Standard-class R2 bucket. The default name used by the local tool
   is `changdao-models-production`.
2. Connect `models.rockhammerlabs.com` as the bucket's custom domain. Do not use
   the rate-limited `r2.dev` URL for production.
3. Create a Cache Rule for the model hostname so all object extensions,
   including `.onnx`, are eligible for caching and origin Cache-Control is
   respected. Enable strong ETags if the zone exposes that setting.
4. For CI, use an R2 `Object Read & Write` token restricted to this bucket.
   Interactive local publishing may use the existing Wrangler login. The app
   itself uses the public custom domain and must never contain that token.

Cloudflare references:

- [R2 public buckets and custom domains](https://developers.cloudflare.com/r2/buckets/public-buckets/)
- [R2 API token scopes](https://developers.cloudflare.com/r2/api/tokens/)
- [R2 object uploads and ETags](https://developers.cloudflare.com/r2/objects/upload-objects/)

## Prepare and validate locally

Stage the trusted upstream files if they are not already present:

```sh
TTS_MODEL_LANGUAGES=en ./scripts/fetch-tts-models.sh
```

Run the release gate. It validates the exact v1 schema, rejects unsafe paths
and duplicate keys, then reads each file sequentially to verify its size,
full-file SHA-256, and every declared chunk offset, size, and SHA-256.

```sh
python3 scripts/validate_remote_model_manifest.py
```

Expected result for this release:

```text
Verified melo-en-fp32-v1: 3 files, 23 chunks, 175420465 bytes
```

The validator uses a 1 MiB read buffer and does not load the 170 MB ONNX file
into memory.

## Review the publication plan

Publishing is a dry run by default:

```sh
python3 scripts/publish_remote_model_r2.py
```

The output contains argument-escaped Wrangler commands with:

- the object names declared by the manifest;
- `--remote`, so a real publish can never silently target local Wrangler state;
- `Standard` storage class;
- `Cache-Control: public, max-age=31536000, immutable, no-transform`;
- `application/octet-stream` for ONNX, UTF-8 text for dictionaries/license,
  and `application/json` for the manifest;
- model objects first, the reused MeloTTS MIT license next, and
  `manifest.json` strictly last.

The last rule is the publication boundary: a client cannot discover a release
before every referenced object has uploaded successfully.

## Execute only after review

Wrangler 4 must be installed and authenticated. Execution requires both an
explicit mutation flag and the exact release ID:

```sh
python3 scripts/publish_remote_model_r2.py \
  --execute \
  --confirm-release melo-en-fp32-v1
```

To use a non-global Wrangler installation, pass its executable path with
`--wrangler`. To use a different bucket, pass `--bucket` explicitly and review
the complete dry-run output again before executing.

R2 object PUT is an overwrite operation. The release path and hash-prefixed
object names are therefore immutable by policy: never republish different
bytes under an existing release ID or object key. Create a new release ID and
manifest for every model change.

## Production verification

After upload, perform these checks against the custom domain before shipping an
app that references the release:

1. `HEAD` every object and verify Content-Length, Content-Type, Cache-Control,
   and ETag are present.
2. Request `Range: bytes=0-0`; require HTTP 206, one response byte, and
   `Content-Range: bytes 0-0/<manifest size>`.
3. Download every object once and independently compare its full SHA-256 with
   the embedded manifest. ETag is an HTTP cache/resume validator and is not a
   substitute for SHA-256, especially for multipart uploads.
4. Repeat a range request and confirm the custom-domain cache serves it.
5. Confirm the bucket cannot be listed, the `r2.dev` endpoint is disabled, and
   no Cloudflare credential appears in an app bundle or repository file.

If any payload upload fails, do not manually publish `manifest.json`. Fix the
cause and rerun the complete validation and dry-run review first.

## Production acceptance — 2026-08-19 08:18:54 CST (UTC+08:00)

Release `melo-en-fp32-v1` was published to the Standard-class bucket
`changdao-models-production` and verified through
`https://models.rockhammerlabs.com`. The custom domain is active with a
minimum TLS version of 1.2, and the public `r2.dev` endpoint is disabled.

The authenticated R2 object listing contained exactly these five objects and
no others (175,425,295 bytes total):

- `tts/melo-en/fp32-v1/5f72fbbc4105b008d-model.onnx` — 170,604,201 bytes
- `tts/melo-en/fp32-v1/d9180223df27dc6a-lexicon.txt` — 4,814,824 bytes
- `tts/melo-en/fp32-v1/96026b19956133d2-tokens.txt` — 1,440 bytes
- `tts/melo-en/fp32-v1/LICENSE-MeloTTS.txt` — 1,096 bytes
- `tts/melo-en/fp32-v1/manifest.json` — 3,734 bytes

Acceptance results:

- Unit tests passed (6/6), and the real release validator passed: three
  payload files, 23 chunks, and 175,420,465 payload bytes.
- `HEAD` returned the declared Content-Length and Content-Type for every
  object, plus ETag, `Accept-Ranges: bytes`, and the immutable Cache-Control
  policy.
- All three payload objects returned 206 with correct Content-Range for both
  the first byte and last byte, and returned 416 for a range beginning exactly
  one byte beyond EOF.
- Full downloads of all three payload objects matched the manifest SHA-256
  values. The downloaded license and manifest were also byte-identical to
  their reviewed local release files.
- The verified SHA-256 values were:
  - model: `5f72fbbc4105b008de8141049c0535b7a99a527ddb80fcbc0c0ac8a046997544`
  - lexicon: `d9180223df27dc6addafbcc2a4236388ebd170d22df89ac7008a24448d37906b`
  - tokens: `96026b19956133d23b7048c0e75466d061f31dea4e848315689259876b531376`
  - license: `e9de51a28213994a28f0e268a25bfc1157d9b49989a0a36131c6a7fa290b413a`
  - manifest: `59dd0f43b39788d4badf975a39a37dc28a1c2251473f82abb69e20f810926f65`
- The manifest was published after the four release artifacts and is present
  as the final discovery object.

One production follow-up remains: responses currently report
`CF-Cache-Status: DYNAMIC`, including repeated range requests. Create and
verify the hostname Cache Rule before app release; a cache HIT is not yet part
of this acceptance result.
