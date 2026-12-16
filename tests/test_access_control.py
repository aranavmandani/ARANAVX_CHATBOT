
import pytest

from backend import access_control


# =========================================================
# Test fixture
# =========================================================

@pytest.fixture
def owned_chat(test_database):

    test_database.save_conversation(
        "private-chat",
        "Private Conversation",
        user_id=1
    )

    return "private-chat"


# =========================================================
# Conversation ownership tests
# =========================================================

def test_conversation_owner(
    test_database,
    owned_chat
):

    assert test_database.owns_conversation(
        owned_chat,
        1
    ) is True


def test_conversation_non_owner(
    test_database,
    owned_chat
):

    assert test_database.owns_conversation(
        owned_chat,
        2
    ) is False


def test_nonexistent_conversation(test_database):

    assert test_database.owns_conversation(
        "missing-chat",
        1
    ) is False


def test_authorized_access(
    test_database,
    owned_chat
):

    access_control.require_conversation_owner(
        test_database,
        owned_chat,
        1
    )


def test_unauthorized_access(
    test_database,
    owned_chat
):

    with pytest.raises(PermissionError):

        access_control.require_conversation_owner(
            test_database,
            owned_chat,
            2
        )


# =========================================================
# Storage isolation tests
# =========================================================

def test_user_storage_isolation(tmp_path):

    user1_path = access_control.safe_storage_path(
        tmp_path,
        1,
        "chat-1"
    )

    user2_path = access_control.safe_storage_path(
        tmp_path,
        2,
        "chat-1"
    )

    assert user1_path != user2_path

    assert user1_path == tmp_path / "1" / "chat-1"

    assert user2_path == tmp_path / "2" / "chat-1"


def test_authorized_storage_paths(
    test_database,
    owned_chat,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        access_control,
        "DOCUMENTS_ROOT",
        tmp_path / "documents"
    )

    monkeypatch.setattr(
        access_control,
        "VECTORSTORE_ROOT",
        tmp_path / "vectorstore"
    )

    documents, vectors = (
        access_control.get_chat_storage_paths(
            test_database,
            1,
            owned_chat
        )
    )

    assert documents == (
        tmp_path / "documents" / "1" / owned_chat
    )

    assert vectors == (
        tmp_path / "vectorstore" / "1" / owned_chat
    )


def test_unauthorized_storage_paths(
    test_database,
    owned_chat
):

    with pytest.raises(PermissionError):

        access_control.get_chat_storage_paths(
            test_database,
            2,
            owned_chat
        )


# =========================================================
# Invalid conversation IDs
# =========================================================

@pytest.mark.parametrize(
    "chat_id",
    [
        "../private-chat",
        "../../documents",
        "/etc/passwd",
        "folder/chat",
        "folder\\chat",
        "..",
        ".",
        "",
        None,
        123,
        "a" * 129,
    ]
)
def test_invalid_chat_id(tmp_path, chat_id):

    with pytest.raises(ValueError):

        access_control.safe_storage_path(
            tmp_path,
            1,
            chat_id
        )


# =========================================================
# Invalid user IDs
# =========================================================

@pytest.mark.parametrize(
    "user_id",
    [
        0,
        -1,
        None,
        "1",
        "../2",
        True,
    ]
)
def test_invalid_user_id(tmp_path, user_id):

    with pytest.raises(ValueError):

        access_control.safe_storage_path(
            tmp_path,
            user_id,
            "chat-1"
        )


# =========================================================
# Symbolic link protection
# =========================================================

def test_symlink_escape(tmp_path):

    root = tmp_path / "documents"

    root.mkdir()

    outside = tmp_path / "outside"

    outside.mkdir()

    (root / "1").symlink_to(
        outside,
        target_is_directory=True
    )

    with pytest.raises(PermissionError):

        access_control.safe_storage_path(
            root,
            1,
            "chat-1"
        )
        
@pytest.fixture
def isolated_storage(tmp_path, monkeypatch):

    documents = tmp_path / "documents"
    vectors = tmp_path / "vectorstore"

    monkeypatch.setattr(
        access_control,
        "DOCUMENTS_ROOT",
        documents
    )

    monkeypatch.setattr(
        access_control,
        "VECTORSTORE_ROOT",
        vectors
    )

    return documents, vectors


def test_delete_owned_storage(
    test_database,
    owned_chat,
    isolated_storage
):

    documents, vectors = (
        access_control.get_chat_storage_paths(
            test_database,
            1,
            owned_chat
        )
    )

    documents.mkdir(parents=True)
    vectors.mkdir(parents=True)

    (documents / "test.pdf").write_bytes(
        b"test document"
    )

    (vectors / "index.faiss").write_bytes(
        b"test index"
    )

    access_control.delete_chat_storage(
        test_database,
        1,
        owned_chat
    )

    assert not documents.exists()
    assert not vectors.exists()


def test_unauthorized_storage_deletion(
    test_database,
    owned_chat,
    isolated_storage
):

    documents, vectors = (
        access_control.get_chat_storage_paths(
            test_database,
            1,
            owned_chat
        )
    )

    documents.mkdir(parents=True)
    vectors.mkdir(parents=True)

    with pytest.raises(PermissionError):

        access_control.delete_chat_storage(
            test_database,
            2,
            owned_chat
        )

    assert documents.exists()
    assert vectors.exists()


def test_delete_missing_storage(
    test_database,
    owned_chat,
    isolated_storage
):

    access_control.delete_chat_storage(
        test_database,
        1,
        owned_chat
    )


def test_delete_storage_preserves_other_user(
    test_database,
    owned_chat,
    isolated_storage
):

    test_database.save_conversation(
        "user2-chat",
        "User 2 Chat",
        user_id=2
    )

    user1_documents, user1_vectors = (
        access_control.get_chat_storage_paths(
            test_database,
            1,
            owned_chat
        )
    )

    user2_documents, user2_vectors = (
        access_control.get_chat_storage_paths(
            test_database,
            2,
            "user2-chat"
        )
    )

    for path in (
        user1_documents,
        user1_vectors,
        user2_documents,
        user2_vectors
    ):

        path.mkdir(parents=True)

    access_control.delete_chat_storage(
        test_database,
        1,
        owned_chat
    )

    assert not user1_documents.exists()
    assert not user1_vectors.exists()

    assert user2_documents.exists()
    assert user2_vectors.exists()


def test_repeated_storage_deletion(
    test_database,
    owned_chat,
    isolated_storage
):

    for _ in range(2):

        access_control.delete_chat_storage(
            test_database,
            1,
            owned_chat
        )
