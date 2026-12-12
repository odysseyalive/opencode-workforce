# auditable-project

A fixture, not a project. It exists so `tests/test_audit_e2e.py` can run the whole org engine
against something that behaves like a small real repo: one source file, one test runner the
survey can cite, and a check that actually passes.

The fixture is copied to a temporary directory before any command runs against it. Nothing
here is executed in place, and nothing here imports the parent repository.
