//! RLT-OXI-001 research harness: one verdict per declaration from nanoda_lib.
//!
//! `nanoda_bin` checks a whole export and stops at the first error. This harness loads the
//! export the same way (`Config` -> `ExportFile`), then checks every declaration on its own,
//! catching the panic nanoda uses to signal an ill-typed declaration, and prints one JSON
//! line per declaration: {"name", "kind", "verdict": "verified"|"rejected"|"error", "detail", "at"}.
//!
//! nanoda signals an ill-typed declaration with its own assertions and panics. A panic
//! raised by the Rust standard library instead (an `unwrap` on `None`, an index out of
//! bounds, an arithmetic overflow, unreachable code) is an internal error of the checker,
//! not a verdict about the declaration, and is reported as "error".
//!
//! Like nanoda_bin, each declaration is checked against the environment of *all* exported
//! declarations; whether a declaration's dependencies also check is RLT's question (closure),
//! not this harness's. All axioms are admitted (`unsafe_permit_all_axioms`) so that kernel
//! checking is compared like for like with OxiLean; the axiom policy is applied by RLT.
//!
//! Usage: rlt-oxi-nanoda-perdecl CONFIG.json   (a nanoda config; see nanoda_lib README)
//! Exit: 0 every declaration verified, 1 some rejected, 2 the export or config was refused.

use std::cell::RefCell;
use std::panic::{self, AssertUnwindSafe};
use std::path::Path;

use nanoda_lib::env::Declar;
use nanoda_lib::name::Name;
use nanoda_lib::util::{Config, NamePtr, TcCtx};

thread_local! { static LAST_PANIC: RefCell<(String, String)> = RefCell::new((String::new(), String::new())); }

const INTERNAL: &[&str] = &[
    "called `Option::unwrap()` on a `None` value",
    "called `Result::unwrap()` on an `Err` value",
    "index out of bounds",
    "attempt to add with overflow",
    "attempt to subtract with overflow",
    "attempt to multiply with overflow",
    "internal error: entered unreachable code",
    "not yet implemented",
    "not implemented",
    "stack overflow",
];

fn render<'t, 'p>(ctx: &TcCtx<'t, 'p>, n: NamePtr<'t>) -> String {
    let mut parts = Vec::new();
    let mut cur = n;
    loop {
        match ctx.read_name(cur) {
            Name::Anon => break,
            Name::Str(pfx, s, _) => {
                let s = ctx.read_string(s).to_string();
                parts.push(if s.is_empty() || s.contains('.') { format!("«{s}»") } else { s });
                cur = pfx;
            }
            Name::Num(pfx, i, _) => {
                parts.push(i.to_string());
                cur = pfx;
            }
        }
    }
    parts.reverse();
    parts.join(".")
}

fn kind(d: &Declar) -> &'static str {
    match d {
        Declar::Axiom { .. } => "axiom",
        Declar::Quot { .. } => "quot",
        Declar::Theorem { .. } => "thm",
        Declar::Definition { .. } => "def",
        Declar::Opaque { .. } => "opaque",
        Declar::Inductive(..) => "inductive",
        Declar::Constructor(..) => "ctor",
        Declar::Recursor(..) => "recursor",
    }
}

fn esc(s: &str) -> String {
    serde_json::to_string(s).unwrap()
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() != 2 {
        eprintln!("usage: rlt-oxi-nanoda-perdecl CONFIG.json");
        std::process::exit(2);
    }
    panic::set_hook(Box::new(|info| {
        let msg = if let Some(s) = info.payload().downcast_ref::<&str>() {
            s.to_string()
        } else if let Some(s) = info.payload().downcast_ref::<String>() {
            s.clone()
        } else {
            "panic".to_string()
        };
        let at = info.location().map(|l| format!("{}:{}", l.file(), l.line())).unwrap_or_default();
        LAST_PANIC.with(|p| *p.borrow_mut() = (msg, at));
    }));
    // Loading (parsing) happens before checking; a refusal there is a broken input, exit 2.
    let loaded = panic::catch_unwind(|| {
        let cfg = Config::try_from(Path::new(&args[1])).map_err(|e| e.to_string())?;
        cfg.to_export_file().map_err(|e| e.to_string())
    });
    let (export_file, skipped) = match loaded {
        Ok(Ok(x)) => x,
        Ok(Err(e)) => {
            eprintln!("rlt-oxi-nanoda-perdecl: refused input: {e}");
            std::process::exit(2);
        }
        Err(_) => {
            let (m, at) = LAST_PANIC.with(|p| p.borrow().clone());
            eprintln!("rlt-oxi-nanoda-perdecl: refused input (panic while loading at {at}): {m}");
            std::process::exit(2);
        }
    };
    if !skipped.is_empty() {
        eprintln!("skipped axioms: {skipped:?}");
    }
    let stack = export_file.config.stack_size_bytes;
    let rejected = std::thread::Builder::new()
        .stack_size(stack)
        .spawn_scoped_compat(&export_file)
        .expect("spawn");
    std::process::exit(if rejected { 1 } else { 0 });
}

trait SpawnCompat {
    fn spawn_scoped_compat(self, ef: &nanoda_lib::util::ExportFile<'_>) -> std::io::Result<bool>;
}

impl SpawnCompat for std::thread::Builder {
    fn spawn_scoped_compat(self, ef: &nanoda_lib::util::ExportFile<'_>) -> std::io::Result<bool> {
        std::thread::scope(|s| {
            let h = self.spawn_scoped(s, || {
                let mut any_rejected = false;
                for (_, d) in ef.declars.iter() {
                    let name = ef.with_ctx(|ctx| render(ctx, d.info().name));
                    LAST_PANIC.with(|p| *p.borrow_mut() = (String::new(), String::new()));
                    let r = panic::catch_unwind(AssertUnwindSafe(|| ef.check_declar(d)));
                    let (verdict, detail, at) = match r {
                        Ok(()) => ("verified", "null".to_string(), "null".to_string()),
                        Err(_) => {
                            let (m, at) = LAST_PANIC.with(|p| p.borrow().clone());
                            let v = if INTERNAL.iter().any(|x| m.starts_with(x)) { "error" } else { "rejected" };
                            any_rejected = true;
                            (v, esc(&m), esc(&at))
                        }
                    };
                    println!("{{\"name\":{},\"kind\":\"{}\",\"verdict\":\"{}\",\"detail\":{},\"at\":{}}}", esc(&name), kind(d), verdict, detail, at);
                }
                any_rejected
            })?;
            Ok(h.join().unwrap_or(true))
        })
    }
}
