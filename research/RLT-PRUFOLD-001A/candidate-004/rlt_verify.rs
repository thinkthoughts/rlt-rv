//! RLT-PRUFOLD-001B Candidate 4: separate reader for saved SP1 core proofs.
//!
//! Differs from `rlt_fib` in four ways. The guest ELF comes from a file whose SHA-256 the caller
//! supplies, so nothing here trusts an embedded program. The proof file must re-encode to the same
//! bytes. Each refusal layer has its own exit code. `splice` reaches SP1's core verifier path.
//!
//! CORE_PATH means SP1 returned `SP1VerificationError::Core`: rejection somewhere in its core verifier
//! path. That path checks shard statements for consistency before any shard proof, so this code does
//! not identify an algebraic step. The printed detail records which check SP1 reported.
//!
//! STATUS: written against the pinned SDK source. Not compiled, not run.
use sp1_sdk::{Elf, HashableKey, Prover, ProverClient, ProvingKey, SP1Proof,
              SP1ProofWithPublicValues, SP1PublicValues, SP1VerificationError};
use std::{env, fs, path::Path, process};

const PARSE: i32 = 10; // proof file does not decode
const ENCODING: i32 = 11; // decodes, but is not the canonical encoding (e.g. trailing bytes)
const IDENTITY: i32 = 12; // wrong proof kind, version or TEE field
const DIGEST: i32 = 13; // public values do not hash to the proof's claimed digest
const CORE_PATH: i32 = 14; // refused within SP1's core verifier path
const REQUEST: i32 = 15; // valid proof of a different request
const ELF_ID: i32 = 16; // ELF is not the registered file
const OTHER: i32 = 17; // any other verifier error
const UNEXPECTED_ACCEPT: i32 = 99;

fn refuse(layer: &str, detail: &str, code: i32) -> ! {
    println!("REFUSED layer={layer} detail={detail}");
    process::exit(code)
}

fn expected(n: u32) -> Vec<u8> {
    let v = match n {
        20 => [20u32, 6765, 3027],
        21 => [21, 3027, 1873],
        _ => panic!("unregistered request"),
    };
    v.into_iter().flat_map(u32::to_le_bytes).collect()
}

fn load_elf(path: &str, want: &str) -> Elf {
    let bytes = fs::read(path).expect("read ELF");
    // SP1PublicValues::hash is plain SHA-256 of its bytes; this avoids adding a dependency.
    let got = hex::encode(SP1PublicValues::from(&bytes).hash());
    if got != want {
        refuse("elf-identity", &got, ELF_ID);
    }
    println!("ELF_SHA256={got}");
    Elf::from(bytes)
}

fn load_proof(path: &str, version: &str) -> SP1ProofWithPublicValues {
    let proof = match SP1ProofWithPublicValues::load(Path::new(path)) {
        Ok(p) => p,
        Err(e) => refuse("parse", &e.to_string(), PARSE),
    };
    // The SDK loader tolerates trailing bytes and falls back to a second format.
    let tmp = env::temp_dir().join(format!("rlt-verify-{}.bin", process::id()));
    proof.save(&tmp).expect("re-encode proof");
    let same = fs::read(&tmp).expect("read re-encoding") == fs::read(path).expect("read proof");
    fs::remove_file(&tmp).expect("remove re-encoding");
    if !same {
        refuse("encoding", "file differs from canonical re-encoding", ENCODING);
    }
    let core = matches!(&proof.proof, SP1Proof::Core(p) if !p.is_empty());
    if !core || proof.sp1_version != version || proof.tee_proof.is_some() {
        refuse("identity", "proof kind, version or TEE field", IDENTITY);
    }
    proof
}

fn refuse_verdict(e: SP1VerificationError) -> ! {
    match e {
        SP1VerificationError::InvalidPublicValues => refuse("public-digest", "InvalidPublicValues", DIGEST),
        SP1VerificationError::Core(e) => refuse("core-path", &e.to_string(), CORE_PATH),
        e => refuse("other", &e.to_string(), OTHER),
    }
}

#[tokio::main]
async fn main() {
    let a: Vec<String> = env::args().collect();
    let mode = a.get(1).map(String::as_str).unwrap_or("");
    let arity = match mode {
        "identity" => 4,
        "verify" | "alter-digest-layer" => 6,
        "splice" => 8,
        _ => 0,
    };
    assert!(arity != 0 && a.len() == arity,
        "identity ELF SHA | verify|alter-digest-layer ELF SHA N PROOF | splice ELF SHA N PROOF DONOR_N DONOR");
    let elf = load_elf(&a[2], &a[3]);
    let client = ProverClient::builder().cpu().build().await;
    let pk = client.setup(elf).await.expect("setup");
    let vkey = pk.verifying_key();
    println!("CIRCUIT_VERSION={}", client.version());
    println!("VKEY_BYTES32={}", vkey.bytes32());
    if mode == "identity" {
        return;
    }

    let n: u32 = a[4].parse().expect("registered request");
    let want = expected(n);
    let mut proof = load_proof(&a[5], client.version());

    if mode == "verify" {
        println!("PUBLIC_VALUES_HEX={}", hex::encode(proof.public_values.as_slice()));
        if let Err(e) = client.verify(&proof, vkey, None) {
            refuse_verdict(e);
        }
        println!("CRYPTO_ACCEPT");
        if proof.public_values.as_slice() != want.as_slice() {
            refuse("request", "valid proof of a different request", REQUEST);
        }
        println!("REQUEST_MATCH");
        return;
    }

    // Both tampering modes require an accepted, matching original first.
    client.verify(&proof, vkey, None).expect("positive control");
    assert_eq!(proof.public_values.as_slice(), want.as_slice());
    if mode == "alter-digest-layer" {
        let mut changed = want;
        changed[4] ^= 1; // lowest bit of the second u32
        proof.public_values = SP1PublicValues::from(&changed);
    } else {
        // Body of the proof for N, public claims of the donor proof. The SHA-256 comparison now
        // passes, so a refusal has to come from the core verifier path.
        let donor = load_proof(&a[7], client.version());
        client.verify(&donor, vkey, None).expect("donor positive control");
        let donor_n: u32 = a[6].parse().expect("donor request");
        assert!(donor_n != n, "donor must prove a different request");
        assert_eq!(donor.public_values.as_slice(), expected(donor_n).as_slice());
        match (&mut proof.proof, &donor.proof) {
            (SP1Proof::Core(body), SP1Proof::Core(claims)) => {
                body.last_mut().unwrap().public_values = claims.last().unwrap().public_values.clone();
            }
            _ => unreachable!("load_proof admits core proofs only"),
        }
        proof.public_values = donor.public_values.clone();
    }
    println!("TAMPERED_PUBLIC_VALUES_HEX={}", hex::encode(proof.public_values.as_slice()));
    match client.verify(&proof, vkey, None) {
        Err(e) => refuse_verdict(e),
        Ok(()) => {
            println!("UNEXPECTED_ACCEPT mode={mode}");
            process::exit(UNEXPECTED_ACCEPT)
        }
    }
}
