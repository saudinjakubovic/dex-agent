from daemon import registry

def test_registry_has_ping():
    registry.load_all()
    assert "ping" in registry.list_names()
