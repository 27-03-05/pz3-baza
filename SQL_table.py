import mysql.connector
from mysql.connector import Error
from contextlib import contextmanager
from typing import List, Dict, Any, Optional, Tuple


class DatabaseManager:
    """Автоматизация CRUD операций с MySQL"""
    
    def __init__(self, config: Dict[str, str]):
        self.config = config
        self.connection = None
    
    def connect(self) -> None:
        """Установка соединения с БД"""
        try:
            self.connection = mysql.connector.connect(**self.config)
        except Error as e:
            raise ConnectionError(f"Ошибка подключения: {e}")
    
    def disconnect(self) -> None:
        """Закрытие соединения"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            self.connection = None
    
    @contextmanager
    def _get_cursor(self, dictionary: bool = False):
        """Контекстный менеджер для курсора"""
        if not self.connection or not self.connection.is_connected():
            self.connect()
        cursor = self.connection.cursor(dictionary=dictionary)
        try:
            yield cursor
            self.connection.commit()
        except Error as e:
            self.connection.rollback()
            raise e
        finally:
            cursor.close()
    
    # CREATE 
    def insert(self, table: str, data: Dict[str, Any]) -> int:
        """Вставка одной записи. Возвращает ID"""
        columns = ', '.join(f"`{k}`" for k in data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        query = f"INSERT INTO `{table}` ({columns}) VALUES ({placeholders})"
        
        with self._get_cursor() as cursor:
            cursor.execute(query, tuple(data.values()))
            return cursor.lastrowid
    
    def insert_many(self, table: str, data: List[Dict[str, Any]]) -> int:
        """Массовая вставка. Возвращает количество строк"""
        if not data:
            return 0
        columns = ', '.join(f"`{k}`" for k in data[0].keys())
        placeholders = ', '.join(['%s'] * len(data[0]))
        query = f"INSERT INTO `{table}` ({columns}) VALUES ({placeholders})"
        values = [tuple(d.values()) for d in data]
        
        with self._get_cursor() as cursor:
            cursor.executemany(query, values)
            return cursor.rowcount
    
    #  READ 
    def select(
        self,
        table: str,
        columns: List[str] = None,
        where: Dict[str, Any] = None,
        order_by: str = None,
        limit: int = None,
        offset: int = None
    ) -> List[Dict[str, Any]]:
        """Выборка записей с фильтрами"""
        cols = ', '.join(f"`{c}`" for c in columns) if columns else '*'
        query = f"SELECT {cols} FROM `{table}`"
        params = []
        
        if where:
            conditions = ' AND '.join(f"`{k}` = %s" for k in where.keys())
            query += f" WHERE {conditions}"
            params = list(where.values())
        
        if order_by:
            query += f" ORDER BY {order_by}"
        if limit:
            query += f" LIMIT {limit}"
        if offset:
            query += f" OFFSET {offset}"
        
        with self._get_cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
    
    def select_one(
        self,
        table: str,
        where: Dict[str, Any],
        columns: List[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Выборка одной записи"""
        result = self.select(table, columns, where, limit=1)
        return result[0] if result else None
    
    def execute_raw(self, query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        """Выполнение произвольного SQL"""
        with self._get_cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()
    
    # UPDATE 
    def update(
        self,
        table: str,
        data: Dict[str, Any],
        where: Dict[str, Any]
    ) -> int:
        """Обновление записей. Возвращает количество изменённых строк"""
        set_clause = ', '.join(f"`{k}` = %s" for k in data.keys())
        where_clause = ' AND '.join(f"`{k}` = %s" for k in where.keys())
        query = f"UPDATE `{table}` SET {set_clause} WHERE {where_clause}"
        params = list(data.values()) + list(where.values())
        
        with self._get_cursor() as cursor:
            cursor.execute(query, params)
            return cursor.rowcount
    
    # DELETE
    def delete(self, table: str, where: Dict[str, Any]) -> int:
        """Удаление записей. Возвращает количество удалённых строк"""
        where_clause = ' AND '.join(f"`{k}` = %s" for k in where.keys())
        query = f"DELETE FROM `{table}` WHERE {where_clause}"
        
        with self._get_cursor() as cursor:
            cursor.execute(query, list(where.values()))
            return cursor.rowcount
    
    def truncate(self, table: str) -> None:
        """Полная очистка таблицы"""
        with self._get_cursor() as cursor:
            cursor.execute(f"TRUNCATE TABLE `{table}`")
    
    # УТИЛИТЫ 
    def exists(self, table: str, where: Dict[str, Any]) -> bool:
        """Проверка существования записи"""
        return self.count(table, where) > 0
    
    def count(self, table: str, where: Dict[str, Any] = None) -> int:
        """Подсчёт записей"""
        query = f"SELECT COUNT(*) FROM `{table}`"
        params = []
        if where:
            conditions = ' AND '.join(f"`{k}` = %s" for k in where.keys())
            query += f" WHERE {conditions}"
            params = list(where.values())
        
        with self._get_cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchone()[0]
    
    def upsert(
        self,
        table: str,
        data: Dict[str, Any],
        unique_keys: List[str]
    ) -> Tuple[int, bool]:
        """INSERT или UPDATE при конфликте. Возвращает (id, created)"""
        try:
            return self.insert(table, data), True
        except Error as err:
            if err.errno == 1062:  # Duplicate entry
                where = {k: data[k] for k in unique_keys}