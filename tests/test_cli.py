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
