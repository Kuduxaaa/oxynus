"""
Make a publisher key and sign plugin packages (`docs/plugins/signing.md`).

    python -m scripts.plugin_sign keygen publisher.key
    python -m scripts.plugin_sign sign my-plugin.zip publisher.key

`keygen` writes the private key (base64, readable by you only) and prints
the public key to give to users. `sign` writes `<package>.sig` next to
the package: the Ed25519 signature of the archive's SHA-256, which
Phantom checks against the publishers the user trusts.
"""

import argparse
import hashlib
import os
import sys

from pathlib import Path

from app.core.plugins.signing import SigningError, fingerprint, generate, sign


def keygen(target: Path) -> int:
    """
    Write a new private key and print its public key.
    """

    if target.exists():
        print(f'{target} exists; choose another file so no key is overwritten', file=sys.stderr)

        return 1

    private, public = generate()
    descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)

    with os.fdopen(descriptor, 'w', encoding='ascii') as handle:
        handle.write(private + '\n')

    print(f'Private key: {target} (keep it secret)')
    print(f'Public key:  {public}')
    print(f'Fingerprint: {fingerprint(public)}')

    return 0


def sign_package(package: Path, key: Path) -> int:
    """
    Write the package's signature next to it.
    """

    try:
        signature = sign(key.read_text(encoding='ascii').strip(), hashlib.sha256(package.read_bytes()).hexdigest())

    except (OSError, SigningError) as error:
        print(f'Cannot sign: {error}', file=sys.stderr)

        return 1

    target = package.with_name(package.name + '.sig')
    target.write_text(signature + '\n', encoding='ascii')
    print(f'Signature: {target}')

    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog='python -m scripts.plugin_sign', description='Make a publisher key and sign plugin packages.')
    commands = parser.add_subparsers(dest='command', required=True)

    make = commands.add_parser('keygen', help='write a new private key and print the public key')
    make.add_argument('key', type=Path)

    signer = commands.add_parser('sign', help='write <package>.sig next to the package')
    signer.add_argument('package', type=Path)
    signer.add_argument('key', type=Path)

    args = parser.parse_args(argv)

    if args.command == 'keygen':
        return keygen(args.key)

    return sign_package(args.package, args.key)


if __name__ == '__main__':
    raise SystemExit(main())
