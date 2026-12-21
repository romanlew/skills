"""Run Git in a checkout. Every report and check reads the repository through this module."""
from pathlib import Path
import re
import subprocess


def git(root, *args, optional=False):
    p = subprocess.run(['git', '--no-optional-locks', '--literal-pathspecs', *args],
                       cwd=root, capture_output=True)
    if p.returncode:
        if optional:
            return None
        raise ValueError(p.stderr.decode(errors='replace').strip() or 'Git command failed')
    return p.stdout.decode(errors='replace').rstrip('\n')


def project():
    return Path(git('.', 'rev-parse', '--show-toplevel'))


# Domains reserved for examples and tests, the local machine, and the guess Git makes without a configured address.
PLACEHOLDER_DOMAIN = re.compile(r'(?i)(?:^|\.)(?:example(?:\.(?:com|org|net))?|invalid|test|localhost|local|\(none\))$')
IDENT = re.compile(r'^(?P<name>.*?)\s*<(?P<email>[^>]*)>')


def placeholder(ident):
    """True for an identity such as `t <a@example.com>`: an address nobody reads, or a name of one character."""
    found = IDENT.match(ident.strip())
    if not found:
        return True
    name, email = found.group('name').strip(), found.group('email').strip()
    return len(name) < 2 or '@' not in email or bool(PLACEHOLDER_DOMAIN.search(email.rsplit('@', 1)[1]))


def identity(root):
    """`Name <email>` that Git would record as the author of the next commit in root, or None."""
    line = git(root, 'var', 'GIT_AUTHOR_IDENT', optional=True)
    found = IDENT.match(line or '')
    return found.group(0) if found else None
