from typing import Any

from fastapi import Query
from pydantic import BaseModel


class PaginationParams:
    def __init__(
        self,
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(20, ge=1, le=200, description="每页条数"),
    ):
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class SortParams:
    def __init__(
        self,
        sort_by: str = Query("id", description="排序字段"),
        sort_order: str = Query("desc", description="排序方向 asc/desc"),
    ):
        self.sort_by = sort_by
        self.sort_order = sort_order

    @property
    def order_clause(self) -> str:
        direction = "ASC" if self.sort_order.lower() == "asc" else "DESC"
        return f"{self.sort_by} {direction}"
