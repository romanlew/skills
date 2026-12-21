"""Builders for the rows of a fake Claude Code session file, shared by the tests that read one."""


def use(name, **data):
    """One tool call block."""
    return dict(type='tool_use', name=name, input=data)


def words(text):
    """One text block."""
    return dict(type='text', text=text)


def assistant(*blocks, **more):
    """One assistant row holding these blocks."""
    return dict(type='assistant', message=dict(content=list(blocks), **more))


def said(text):
    return assistant(words(text))


def ran(command):
    return assistant(use('Bash', command=command))


def loaded(name):
    return assistant(use('Skill', skill=name))


def asked(text):
    return dict(type='user', message=dict(content=[words(text)]))
