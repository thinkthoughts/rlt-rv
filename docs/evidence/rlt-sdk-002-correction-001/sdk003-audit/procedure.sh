# diagnostic only: wrappers reachable solely through PATH, logging each execution with its phase
. /home/rltacc/opt/env.sh
T=$HOME/trip; rm -rf $T; mkdir -p $T/bin
for p in "oxilean-verify $HOME/opt/oxi-build/oxilean-verify" "rlt-oxi-nanoda-perdecl $HOME/ambient/rlt-oxi-nanoda-perdecl"; do set -- $p
 printf '#!/bin/sh\necho "$(cat %s/phase) %s $1" >> %s/log\nexec %s "$@"\n' $T $1 $T $2 > $T/bin/$1; chmod 755 $T/bin/$1; done
python3 - <<P
import json,hashlib
p=json.load(open("$HOME/opt/oxi-build/build-provenance.json")); p["executable_sha256"]=hashlib.sha256(open("$T/bin/oxilean-verify","rb").read()).hexdigest()
json.dump(p,open("$T/bin/build-provenance.json","w"))
P
export PATH=$T/bin:$HOME/.cargo/bin:/usr/local/bin:/usr/bin:/bin
OXI=$RLT_SDK_OXILEAN_VERIFY; unset RLT_SDK_OXILEAN_VERIFY; cd $HOME/src-dry; : > $T/log
ph() { echo $1 > $T/phase; }
ph regression-backends-absent; PYTHONPATH=src $PYTHON -m unittest $(cd tests && ls test_*.py | grep -v test_replay | sed "s/^/tests./;s/\.py$//") 2>&1 | tail -3
acc() { sh sdk/scripts/acceptance.sh --python $PYTHON --rlt-source $HOME/opt/rlt.git "$@" > $T/acc-$1.log 2>&1; echo "exit $?"; grep -E "lean backend|nanoda|SDK tests:" $T/acc-$1.log; }
ph sdk-backends-absent; acc --wheels $HOME/acc-dry/sdk003/wheels
export RLT_SDK_OXILEAN_VERIFY=$OXI RLT_SDK_NANODA_PINNED=$HOME/opt/nanoda-pinned/rlt-oxi-nanoda-perdecl RLT_SDK_NANODA_PATCHED=$HOME/opt/nanoda-patched-candidate/rlt-oxi-nanoda-perdecl
ph nanoda-regression; PYTHONPATH=src:sdk/src $PYTHON -m rlt_sdk lean nanoda-regression --variant pinned --nanoda $RLT_SDK_NANODA_PINNED | tail -2
ph regression-backends-present; PYTHONPATH=src $PYTHON -m unittest $(cd tests && ls test_*.py | grep -v test_replay | sed "s/^/tests./;s/\.py$//") 2>&1 | tail -3
ph sdk-backends-present; acc --no-skips
echo "== executions of PATH-only backends, by phase"; cut -d' ' -f1,2 $T/log | sort | uniq -c
