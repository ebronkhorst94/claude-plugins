# Toolchain install

Install only what's missing. If an install fails, show the error and stop. Don't fall back silently.

## Spring Boot CLI

| Platform | Install command |
|---|---|
| **macOS (default, preferred)** | `brew tap spring-io/tap && brew install spring-boot` |
| macOS without Homebrew | Offer to install Homebrew first (`/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`). Fallbacks: MacPorts `sudo port install spring-boot-cli`, or SDKMAN (below). |
| Linux / WSL | SDKMAN: `curl -s "https://get.sdkman.io" \| bash && source "$HOME/.sdkman/bin/sdkman-init.sh" && sdk install springboot` |
| Windows (PowerShell) | Scoop: `scoop bucket add extras; scoop install springboot` |
| Anything else | Download `spring-boot-cli-<version>-bin.zip` from the Spring repository, unzip it, and add its `bin/` to `PATH`. |

**Untrusted tap.** Newer Homebrew versions refuse formulas from third-party taps until they're trusted ("Refusing to load formula … from untrusted tap"). Ask the user before running `brew trust --formula spring-io/tap/spring-boot`, then install again. Trusting a tap is the user's decision; never do it without asking. If they decline, skip the CLI and use the start.spring.io API fallback in Step 4.

Check the install with `spring --version` before you continue.

## JDK

| Platform | Install command |
|---|---|
| macOS | `brew install openjdk` (always the latest GA), then `sudo ln -sfn $(brew --prefix)/opt/openjdk/libexec/openjdk.jdk /Library/Java/JavaVirtualMachines/openjdk.jdk` so the system finds it |
| Linux / WSL | `sdk install java` (SDKMAN's default is the latest Temurin), or the distro package for the newest JDK |
| Windows | `scoop bucket add java; scoop install temurin-jdk` (or `winget install EclipseAdoptium.Temurin.<N>.JDK`) |

The macOS symlink needs `sudo`. Ask the user to run it themselves (`! sudo ln -sfn …`) rather than running it for them.

## When the installed JDK is older than `$JAVA`

Say so and offer two options:

- `Upgrade to latest (Recommended)`: install the newest JDK as above.
- `Keep JDK <installed>`: target the **highest version in `$JAVA_SUPPORTED` that is ≤ the installed major version**. Initializr only lists LTS and latest releases (e.g. `27,25,21,17`), so a JDK 26 install targets 25. The project then builds with the JDK the user already has. With Gradle, replace the generated toolchain block with `options.release` (see Step 5 in SKILL.md), because a Gradle toolchain requires that exact JDK to be installed.

If no listed version is ≤ the installed JDK, an upgrade is required. Say so and stop.
