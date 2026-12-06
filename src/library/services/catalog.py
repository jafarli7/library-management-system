from library.domain import Copy, Title
from library.errors import DuplicateBarcodeError, DuplicateIsbnError, InvalidStateError, NotFoundError
from library.ports import CopyRepository, TitleRepository


class CatalogService:
    def __init__(self, titles: TitleRepository, copies: CopyRepository) -> None:
        self._titles = titles
        self._copies = copies

    def add_title(self, isbn: str, name: str, author: str, copies: int | list[str] = 1) -> Title:
        clean_isbn = isbn.strip()
        if self._titles.find_by_isbn(clean_isbn) is not None:
            raise DuplicateIsbnError(f"ISBN already exists: {clean_isbn}")

        if isinstance(copies, int):
            if copies < 1:
                raise ValueError("At least 1 copy is required.")
            barcodes = [f"{clean_isbn}-{i:03d}" for i in range(1, copies + 1)]
        else:
            if not copies:
                raise ValueError("At least 1 copy is required.")
            barcodes = [b.strip() for b in copies]

        for bc in barcodes:
            if self._copies.get_by_barcode(bc) is not None:
                raise DuplicateBarcodeError(f"Barcode already exists: {bc}")

        title = self._titles.add(Title(title_id=None, isbn=clean_isbn, name=name.strip(), author=author.strip()))
        for bc in barcodes:
            self._copies.add(Copy(copy_id=None, barcode=bc, title_id=title.title_id, status="AVAILABLE"))
        return title

    def search(self, text: str) -> list[Title]:
        return self._titles.search(text.strip())

    def mark_lost(self, barcode: str) -> Copy:
        copy = self._copies.get_by_barcode(barcode.strip())
        if copy is None:
            raise NotFoundError(f"Copy not found: {barcode}")
        if copy.status == "LOST":
            raise InvalidStateError(f"Copy is already marked LOST: {barcode}")
        copy.status = "LOST"
        self._copies.save(copy)
        return copy
