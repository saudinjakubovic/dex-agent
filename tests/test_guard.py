from daemon.guard import is_system_path, guard_shell, GuardError

def test_system_block():
    assert is_system_path(r"C:\Windows\System32")

def test_shell_block():
    try:
        guard_shell("del C:\\Windows\\System32\\foo.dll")
        assert False
    except GuardError:
        assert True
