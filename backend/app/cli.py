import argparse
import asyncio
import json
from pathlib import Path

from app.bootstrap import seed_foundation
from app.core.config import get_settings
from app.db.session import AsyncSessionFactory
from app.importers.docx_importer import import_docx
from app.repositories.user import UserRepository
from app.services.statistic_bulk import StatisticBulkPublisher


async def _seed() -> None:
    async with AsyncSessionFactory() as session:
        await seed_foundation(session, get_settings())
    print("Foundation roles and administrator are ready.")


async def _import_docx(source: Path, artifact_dir: Path) -> None:
    settings = get_settings()
    async with AsyncSessionFactory() as session:
        await seed_foundation(session, settings)
        result = await import_docx(
            session,
            source_path=source,
            artifact_dir=artifact_dir,
            actor_email=settings.initial_admin_email,
        )
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


async def _approve_all_statistics() -> None:
    settings = get_settings()
    async with AsyncSessionFactory() as session:
        actor = await UserRepository(session).get_by_email(settings.initial_admin_email)
        if actor is None or not actor.has_role("ADMIN"):
            raise RuntimeError("The configured initial administrator is not available")
        result = await StatisticBulkPublisher(session).publish_all(actor=actor)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(prog="banklytics")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("seed", help="Create system roles and the initial administrator")
    import_parser = subcommands.add_parser(
        "import-docx", help="Stage and import the banking statistical analysis DOCX"
    )
    import_parser.add_argument("source", type=Path)
    import_parser.add_argument("--artifact-dir", type=Path, default=Path("import_artifacts"))
    approve_parser = subcommands.add_parser(
        "approve-all-statistics",
        help="Publish every statistic and select the latest version in each series",
    )
    approve_parser.add_argument(
        "--confirm-publish-all",
        action="store_true",
        help="Confirm that draft and low-confidence records should be published",
    )
    arguments = parser.parse_args()

    if arguments.command == "seed":
        asyncio.run(_seed())
    elif arguments.command == "import-docx":
        asyncio.run(_import_docx(arguments.source, arguments.artifact_dir))
    elif arguments.command == "approve-all-statistics":
        if not arguments.confirm_publish_all:
            parser.error("approve-all-statistics requires --confirm-publish-all")
        asyncio.run(_approve_all_statistics())


if __name__ == "__main__":
    main()
