import subprocess,sys
p='crates/temps-revenue/src/service/import.rs'; o=open(p).read()
def one(a,b):
    assert o.count(a)==1,(a,o.count(a)); return o.replace(a,b)
ext="            customers.extend(row.customer);\n"
loop=o[o.index("        for customer_ref in &customers {"):o.index("        txn.commit().await?;")]
M={'never set':one(loop,''),
'stale rows left out':one("Ok(UpsertOutcome::SkippedStale) => outcome.skipped_stale += 1,","Ok(UpsertOutcome::SkippedStale) => { outcome.skipped_stale += 1; continue; }"),
'only the last customer':one(ext,"            customers.clear();\n"+ext),
'only new rows':one("Ok(UpsertOutcome::SkippedStale) => outcome.skipped_stale += 1,","Ok(UpsertOutcome::SkippedStale) => { outcome.skipped_stale += 1; customers.clear(); continue; }"),
'after each row, before the next':one(loop,'').replace(ext,"            if let Some(c) = &row.customer { if customers.insert(c.clone()) { project_customer_churn(&txn, &integration, c).await?; } }\n"),
}
k=int(sys.argv[1]); bad=0
for n,t in list(M.items())[k::1]:
    assert t!=o,n
    open(p,'w').write(t)
    r=subprocess.run("cargo test -p temps-revenue --test end_to_end 2>&1",shell=True,capture_output=True,text=True)
    c='test result: FAILED' in r.stdout; bad+=not c
    print('FAULT',n,'caught by '+','.join(sorted({l.split()[1] for l in r.stdout.splitlines() if l.startswith('test ') and l.endswith('FAILED')})) if c else 'MISSED '+r.stdout[-900:],flush=True)
open(p,'w').write(o); print('TOTAL',len(M),'missed',bad); sys.exit(bad>0)
