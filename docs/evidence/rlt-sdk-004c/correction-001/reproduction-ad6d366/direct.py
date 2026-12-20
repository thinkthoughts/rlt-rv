import sys, hashlib, json
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else "sdk/src")  # the SDK sources under test
from rlt_sdk.workspace import semantic as S
from rlt_sdk.workspace._io import canonical
p = S.load_policy(canonical({"format": "rlt-sdk/comparison-policy/1", "id": "t", "version": "1.0.0", "applies_to": {"document": "t"},
    "canonicalization": {"id": "rlt-sdk/json-canonical", "version": "1"}, "unknown_fields": "fail",
    "rules": [{"path": ["a"], "presence": "required", "type": {"kind": "int"}, "comparator": "exact"}]}))
h = lambda b: hashlib.sha256(b).hexdigest()
for name, L, R, lrec in (("null vs object", b"null", b'{"a":1}', None), ("null vs null", b"null", b"null", None),
                         ("null vs ' null\\n'", b"null", b" null\n", None), ("null, digest mismatch", b"null", b"null", "0"*64)):
    r = S.compare(p, S.raw(L, lrec or h(L)), S.raw(R, h(R)))
    print(f"{name:24} verdict={r['verdict']:14} rule={r['rule']} integrity={r['inputs']['left']['integrity']}/{r['inputs']['right']['integrity']} "
          f"canon={r['identities']['canonical_identical']} raw={r['identities']['raw_byte_identical']} reason={r['reason']!r}")
