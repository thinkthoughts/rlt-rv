# RLT-CPFS-001A — Custody receipt 001

2026-12-27 (operator local date). Supplements held-out commitment receipt dd7b340a29ef46b7076bf2251714c279e39d1d45.

## Archive identity and evidence

| Field | Expected / reported |
|---|---|
| Encrypted archive | RLT-CPFS-001A-holdout-custody.tar.age |
| Archive SHA-256 | abefd4088e94cee2ff5819eccc133c028df4988d238969818593580889a2c424 |
| Archive size | 10,422 bytes (author-reported) |
| Encryption | age v1 passphrase mode (scrypt), author-reported |
| Original fixture SHA-256 | a59f327ec134549ab6980b87afe7c378b0d7e9c9d3ef929a879d2cf1954730ef |

The separate fixture-author session reported verifying the original fixture digest, encrypting exactly the fixture, generator, structural checker and commitment record, successfully decrypting and comparing all four original files byte-for-byte with a separate age CLI, and observing wrong-password refusal. These are author reports, not independently replayed observations in this session.

The operator supplied a macOS terminal transcript of a completed `shasum -a 256` on the encrypted archive stored on the offline SSD. The reported digest exactly equals the author-reported encrypted archive digest listed above. Archive transfer integrity: **MATCH (operator-reported checksum)**. An earlier mixed-paste terminal error was not counted as successful verification; the subsequent direct single-command transcript supplies the matching value.

The registration/developer session has not received the archive bytes, decryption password, fixture bytes, or undisclosed inputs. No independent decrypted-content validation or authenticated custody claim is made by this receipt. The owner has acknowledged the separate-storage requirement; actual separate password retention and timing attestation require explicit confirmation before implementation. The custodian must retain the password in a separately secured location and release archive/password only to the independent operator after developer/harness/candidate freeze. The original author session containing both is excluded from developer access.

## Outstanding authorization

Confirm separate passphrase retention and pre-development timing, approve Amendment 001 and the backend preflight arrangement, then begin developer implementation on the registered accepted base. No private inputs may be disclosed to the developer; no test execution or 001B authorized here. CPFS Runner remains NOT_RUN.

No credentials, password, private archive or private fixture bytes are committed.
