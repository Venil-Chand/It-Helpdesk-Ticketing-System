# Password blocklist

`common_passwords.txt.gz` lists **937,323** common and breached passwords, from 8 to 1,024 characters (859,984 of them are 8 to 15 characters long). The application refuses any of them as a new password. Matching ignores letter case (Unicode case folding).

The check runs **entirely offline**. Submitted passwords are never sent to any external service.

## How it was built

Rebuilt when the minimum password length was lowered from 16 to 8 characters, so that the list covers every length the policy accepts:

```bash
S=SecLists/Passwords/Common-Credentials
python scripts/build_password_blocklist.py \
    $S/100k-most-used-passwords-NCSC.txt \
    $S/Pwdb_top-1000000.txt \
    $S/xato-net-10-million-passwords-1000000.txt \
    --long-only $S/Pwdb_top-10000000.txt
```

- The first three sources contribute every entry from 8 to 1,024 characters (the password length limits). Shorter passwords are already refused by the minimum-length rule.
- `--long-only` sources contribute only entries of **16 characters or more**, exactly as before the minimum was lowered. The top-10-million list has 6.5 million entries of 8 to 15 characters; including them would make the list 6.8 million entries, 25 MB on disk and about 670 MB of memory in every process that sets a password. Its long entries are kept, so the list covers everything it covered before (all 77,339 previous entries are still in it).
- The script case-folds and de-duplicates the entries, sorts them, and gzips them with a fixed timestamp, so the same sources always give the same content:

| Checksum | SHA-256 |
|---|---|
| Content (after decompressing) | `8dcc3f8cfcfa63f4994d66198f659d858d43b91fbb768f30123b1c56fd67ab5a` |
| File, as built with zlib 1.3.1 | `c9c36e385a321b80a80fe5747bfbabfb8a0cea1b18305b8fc5f686968abe3e2a` |

The file checksum depends on the zlib version used for compression; a rebuild elsewhere must match the content checksum. Both are checked by `tests/test_password_policy.py`.

**Cost:** loading the list adds about 90 MB of memory and 0.3 seconds, once, in each process that sets a password (measured with Python 3.13). The previous 16-character list needed about 8 MB.

All sources come from [SecLists](https://github.com/danielmiessler/SecLists) (MIT licence), pinned at commit `e6b76a2dcacb52442672399a549f44947548b30d`, folder `Passwords/Common-Credentials/`:

| File | Origin | Used for | SHA-256 |
|---|---|---|---|
| `100k-most-used-passwords-NCSC.txt` | UK NCSC list of the 100,000 most frequent passwords in Have I Been Pwned breach data | 8–1,024 characters | `c2e5696882c603b76bb67a47ee970897e5a76fc4c3f5547abe3d0ca340c576e0` |
| `Pwdb_top-1000000.txt` | Most frequent passwords in public breach compilations | 8–1,024 characters | `e9a88f67aafe65496682dc374559ee714e978bee50314767494c3e37a18c9fc8` |
| `xato-net-10-million-passwords-1000000.txt` | Xato 10-million-password corpus, top 1 million | 8–1,024 characters | `424a3e03a17df0a2bc2b3ca749d81b04e79d59cb7aeec8876a5a3f308d0caf51` |
| `Pwdb_top-10000000.txt` | As above, top 10 million | 16–1,024 characters only (`--long-only`) | `18dc49ca32b62455a61e3398f4ab9f93eb700ff142fa0d4b9fd11a727f3b80e4` |

## Limits

- **Frequent passwords only.** The list covers passwords that appear often in breaches, not every breached password. Long, rare passwords from a single breach are not included, and 8 to 15 character passwords that appear only in the top-10-million list (not in the top-1-million lists) are not included either.
- **Exact match only.** Variations not in the list (for example a common phrase with an extra symbol) are accepted, unless they are also refused as a repeated or sequential pattern or for containing the username.
- **Rebuild when needed.** Rebuild the file when the sources are refreshed or whenever the minimum length is lowered, and update the checksums above and in `tests/test_password_policy.py`.
- **Online checks are off.** Checking every breached password would need an online service such as the Have I Been Pwned range API. That is **not** used, and would need explicit approval.
