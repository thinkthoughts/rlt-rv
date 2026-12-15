. /home/rltacc/opt/env.sh
C=$1; rm -rf $HOME/src-dry $HOME/acc-dry
git clone -q $HOME/opt/rlt-rv.git $HOME/src-dry && cd $HOME/src-dry && git checkout -q --detach $C
# stand-in for the SDK-003 stage: only what later stages read
cat > $HOME/opt/stub.sh <<'S'
O=$1; mkdir -p $O; cp -r $HOME/opt/rlt.git $O/rlt.git; $PYTHON -m venv $O/tools
PYTHON=$O/tools/bin/python sh sdk/scripts/build-dist.sh $O/dist >/dev/null; mkdir $O/wheels; cp $O/dist/*.whl $O/wheels/
mkdir $O/nanoda-pinned; cp $HOME/opt/nanoda-pinned/* $O/nanoda-pinned/; printf 'stage\ttest\treason\n' > $O/skips.tsv; echo STUB
S
sed "s#sh scripts/sdk003-acceptance.sh#sh $HOME/opt/stub.sh#" scripts/sdk002-acceptance.sh > scripts/dry.sh
exec sh scripts/dry.sh $HOME/acc-dry --build-nanoda
