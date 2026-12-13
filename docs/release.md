# Releasing ShawnOS

[Home](../README.md) · [Development](development.md) · [Changelog](../CHANGELOG.md)

Publish releases from reviewed commits on `main`. The release ISO, tag, version
labels, and test records should all identify the same source.

## Prepare the version

1. Create a small release branch from current `main`.
2. Add a dated changelog entry describing the changes users will see.
3. Update the version in the build, boot menu, desktop panel, About, Terminal,
   and serial boot marker. Update the matching test expectations and CI artifact
   name too.
4. Build and test the branch, then open a PR using the repository template.
5. Review and merge after CI passes. Confirm CI also passes on the exact merged
   `main` commit chosen for the release.

The current version strings are in `Makefile`, `limine.conf`, `kernel/src/boot.cpp`,
`kernel/src/desktop.cpp`, the smoke, desktop, panic, and timer tests, the README,
and `.github/workflows/ci.yml`.

## Verify the ISO

Start with a clean build in the project directory. `make clean` removes generated
build output, so copy any evidence you need to keep before running it.

```sh
make clean
make TOOLCHAIN=llvm
make test TOOLCHAIN=llvm
```

Also run the [640×480 desktop checks](development.md#smaller-display). Boot the
exact release ISO in Windows VirtualBox from a powered-off state. Check mouse,
keyboard, visible version, and advancing uptime. Record the VM settings and
any configuration that still needs testing.

The default ISO is `build/myos-x86_64.iso`. Its original filename is retained for
build compatibility. Use the chosen ShawnOS version in the downloadable asset
name.

## Tag and publish

After owner approval, fetch `main` and check its commit.

```sh
git fetch origin main
git log -1 --format='%H %s' origin/main
```

Confirm that this is the exact commit that passed the release checks. If it has
changed, test the new commit before tagging it. Once confirmed, create an
annotated tag on that commit and push the tag. For the next patch release,
the commands would be as follows.

```sh
git tag -a v0.4.1 origin/main -m "ShawnOS v0.4.1"
git push origin v0.4.1
```

Create the GitHub release in
[Intality/ShawnOS](https://github.com/Intality/ShawnOS/releases) and attach the
following files.

- The tested ISO, named for the release, such as `ShawnOS-v0.4.1.iso`.
- `SHA256SUMS`, calculated from that exact ISO.
- Release notes with the commit, build tools, passed checks, and known limits.

When creating a checksum, run `sha256sum ShawnOS-v0.4.1.iso > SHA256SUMS` in the
asset directory. Keep test-only panic, timer, and memory ISOs in the test evidence.

Review the uploaded assets and their hashes before publishing the draft. Use
the title's **Experimental Beta** wording for the current development releases.
The owner chooses GitHub's prerelease and Latest settings. v0.4.0 is published
as Latest with Experimental Beta in its title.

Keep source edits, commits, and pushes visible in Ubuntu's VS Code workflow.
Publication requires the owner's authorization for that release.
