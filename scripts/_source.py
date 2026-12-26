"""Shared by the scripts beside it: reads C/C++ sources from git and splits code from comments."""
import re
import signal
import subprocess

SUFFIXES = ('.c', '.cc', '.cpp', '.cxx', '.h', '.hh', '.hpp', '.inc')
TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|//(?:\\\n|[^\n])*|/\*.*?\*/', re.S)
NAME = re.compile(r'([A-Za-z_~][\w:~]*)\s*\(')
TYPE = re.compile(r'\s*(struct|class|union|enum|typedef)\b[^(]*$')
SCOPE = re.compile(r'\s*(namespace\b[^(]*|extern\s*"C(\+\+)?"\s*)$')
ATTRIBUTE = re.compile(r'__attribute__\s*\(\(.*?\)\)')


def end_with_pipe():
    """Ends the script quietly when its output goes to a `head` that has read enough."""
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)


def git(*args, ok=(0,), stdin=None):
    p = subprocess.run(['git', *args], capture_output=True, input=stdin)
    if p.returncode not in ok:
        raise SystemExit(f'git {" ".join(args[:3])}: {p.stderr.decode(errors="replace").strip()}')
    return p.stdout


def read_tree(rev, paths, suffixes=SUFFIXES):
    """{path: text} of the tracked files under the pathspecs, at rev or (None) in the working tree."""
    out = {}
    if rev is None:
        for path in git('ls-files', '-z', '--', *paths).decode().split('\0'):
            if path and path.endswith(suffixes):
                try:
                    with open(path, errors='replace') as stream:
                        out[path] = stream.read()
                except (FileNotFoundError, IsADirectoryError):
                    continue
    else:
        listed = git('grep', '-lIz', '-e', '', rev, '--', *paths, ok=(0, 1)).decode()
        names = [n[len(rev) + 1:] for n in listed.split('\0') if n.endswith(suffixes)]
        data = git('cat-file', '--batch', stdin=''.join(f'{rev}:./{n}\n' for n in names).encode())
        at = 0
        for n in names:
            end = data.index(b'\n', at)
            size = int(data[at:end].split()[-1])
            out[n] = data[end + 1:end + 1 + size].decode(errors='replace')
            at = end + size + 2
    if not out:
        raise SystemExit(f'no matching files at {rev or "the working tree"} under {" ".join(paths)}')
    return out


def split_comments(text):
    """(code, comments): the text with the other part blanked, so that line numbers stay."""
    def blank(s):
        return re.sub(r'[^\n]', ' ', s)
    code, comments, at = [], [], 0
    for m in TOKEN.finditer(text):
        before, token = text[at:m.start()], m.group()
        is_comment = token.startswith(('//', '/*'))
        code += [before, blank(token) if is_comment else token]
        comments += [blank(before), token if is_comment else blank(token)]
        at = m.end()
    return ''.join(code) + text[at:], ''.join(comments) + blank(text[at:])


def functions(text):
    """(name, first line, last line) of each definition whose closing brace is in column 0."""
    out, start, name, header = [], None, None, []
    for i, line in enumerate(text.split('\n')):
        if start is not None:
            if line.startswith('}'):
                if name:
                    out.append((name, start, i))
                start, header = None, []
            continue
        if not line.strip() or line.startswith(('#', '//', '/*', ' *')) or line.rstrip().endswith((';', '}')):
            header = []
            continue
        header.append(line)
        if line.rstrip().endswith('{'):
            head = ATTRIBUTE.sub('', ' '.join(header).rstrip()[:-1])
            header = []
            if SCOPE.match(head):
                continue
            m = None if TYPE.match(head) or '=' in head.split('(')[0] else NAME.search(head)
            start, name = i, m.group(1) if m else None
    return out
