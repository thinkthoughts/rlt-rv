fn main() {
    // Retain the upstream guest; make the nested guest build lock-enforcing.
    sp1_build::build_program_with_args(
        "../program",
        sp1_build::BuildArgs {
            locked: true,
            ..Default::default()
        },
    );
}
