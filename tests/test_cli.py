from open_osint.cli import main


def test_cli_smoke(tmp_path, capsys):
    assert main(["--workspace", str(tmp_path), "new-case", "--id", "demo", "--title", "Demo"]) == 0
    assert (
        main(
            [
                "--workspace",
                str(tmp_path),
                "add-url",
                "demo",
                "--url",
                "https://example.org",
                "--publisher",
                "Example",
                "--method",
                "manual",
            ]
        )
        == 0
    )
    assert "registered_not_fetched" in capsys.readouterr().out



def test_export_cannot_overwrite_workspace(tmp_path, capsys):
    workspace_path = tmp_path / "workspace"
    assert (
        main(
            [
                "--workspace",
                str(workspace_path),
                "new-case",
                "--id",
                "export-guard",
                "--title",
                "Export guard",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert (
        main(
            [
                "--workspace",
                str(workspace_path),
                "export",
                "export-guard",
                "--out",
                str(workspace_path / "export-guard" / "case.json"),
            ]
        )
        == 2
    )
    assert "outside the workspace" in capsys.readouterr().err
    assert (workspace_path / "export-guard" / "case.json").is_file()
