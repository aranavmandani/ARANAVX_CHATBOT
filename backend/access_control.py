
import re

from pathlib import Path
import shutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DOCUMENTS_ROOT = PROJECT_ROOT / "documents"

VECTORSTORE_ROOT = PROJECT_ROOT / "vectorstore"


CHAT_ID_PATTERN = re.compile(
    r"[A-Za-z0-9_-]{1,128}"
)


# =========================================================
# Verify conversation ownership
# =========================================================

def require_conversation_owner(
    database,
    chat_id,
    user_id
):

    if not database.owns_conversation(
        chat_id,
        user_id
    ):

        raise PermissionError(
            "Conversation access denied."
        )


# =========================================================
# Validate storage identifiers
# =========================================================

def validate_storage_identifiers(
    user_id,
    chat_id
):

    if (
        type(user_id) is not int
        or user_id <= 0
    ):

        raise ValueError("Invalid user ID.")

    if (
        not isinstance(chat_id, str)
        or not CHAT_ID_PATTERN.fullmatch(chat_id)
    ):

        raise ValueError("Invalid conversation ID.")


# =========================================================
# Generate a safe storage path
# =========================================================

def safe_storage_path(
    root,
    user_id,
    chat_id
):

    validate_storage_identifiers(
        user_id,
        chat_id
    )

    root = Path(root).resolve()

    user_root = root / str(user_id)

    path = user_root / chat_id

    if user_root.is_symlink() or path.is_symlink():

        raise PermissionError(
            "Invalid storage location."
        )

    resolved_path = path.resolve()

    if not resolved_path.is_relative_to(root):

        raise PermissionError(
            "Invalid storage location."
        )

    return resolved_path


# =========================================================
# Authorized conversation storage
# =========================================================

def get_chat_storage_paths(
    database,
    user_id,
    chat_id
):

    validate_storage_identifiers(
        user_id,
        chat_id
    )

    require_conversation_owner(
        database,
        chat_id,
        user_id
    )

    document_path = safe_storage_path(
        DOCUMENTS_ROOT,
        user_id,
        chat_id
    )

    vectorstore_path = safe_storage_path(
        VECTORSTORE_ROOT,
        user_id,
        chat_id
    )

    return document_path, vectorstore_path


def safe_child_path(parent, name):

    if (
        not isinstance(name, str)
        or not name
        or name in {".", ".."}
        or "/" in name
        or "\\" in name
        or "\x00" in name
    ):

        raise ValueError("Invalid storage name.")

    parent = Path(parent).resolve()

    child = parent / name

    if child.is_symlink():

        raise PermissionError(
            "Symbolic links are not allowed."
        )

    resolved_child = child.resolve()

    if resolved_child.parent != parent:

        raise PermissionError(
            "Invalid storage location."
        )

    return resolved_child

def delete_chat_storage(database, user_id, chat_id):

    document_path, vectorstore_path = (
        get_chat_storage_paths(
            database,
            user_id,
            chat_id
        )
    )

    # Validate both locations before deleting either.
    for path in (document_path, vectorstore_path):

        if path.is_symlink():
            raise PermissionError(
                "Invalid storage location."
            )

        if path.exists() and not path.is_dir():
            raise PermissionError(
                "Invalid storage directory."
            )

    # Remove PDF and FAISS storage.
    for path in (document_path, vectorstore_path):

        if path.exists():
            shutil.rmtree(path)