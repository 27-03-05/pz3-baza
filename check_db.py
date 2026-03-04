# db_connector.py - Подключение к MySQL на Jino.ru

import mysql.connector
from mysql.connector import Error


def test_connection(config):
    """Проверка подключения к БД Jino.ru"""
    connection = None
    try:
        print(f"Подключаюсь к {config['host']}...")
        
        connection = mysql.connector.connect(**config)
        
        if connection.is_connected():
            db_info = connection.get_server_info()
            print(f"✓ Успешно! Версия MySQL: {db_info}")
            
            cursor = connection.cursor(dictionary=True)
            
            # Проверка базы данных
            cursor.execute(f"USE `{config['database']}`")
            print(f"✓ База данных '{config['database']}' выбрана")
            
            # Список таблиц
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            
            if tables:
                print(f"\nТаблицы в базе ({len(tables)}):")
                for table in tables:
                    table_name = list(table.values())[0]
                    print(f"  - {table_name}")
            else:
                print("\nБаза данных пуста (нет таблиц)")
            
            cursor.close()
            return True
            
    except Error as e:
        print(f"✗ Ошибка: {e}")
        return False
        
    finally:
        if connection and connection.is_connected():
            connection.close()
            print("\n✓ Соединение закрыто")


# ========== КОНФИГУРАЦИЯ ==========
DB_CONFIG = {
    'user': 'j30084097_137',
    'password': 'Gruppa137',
    'host': 'mysql.65e3ab49565f.hosting.myjino.ru',
    'database': 'j30084097_137',
    'raise_on_warnings': True,
    'connection_timeout': 10
}


if __name__ == "__main__":
    print("=" * 50)
    print("ПРОВЕРКА ПОДКЛЮЧЕНИЯ К БД JINO.RU")
    print("=" * 50)
    
    success = test_connection(DB_CONFIG)
    
    print("=" * 50)
    print("Статус:", "УСПЕХ" if success else "ОШИБКА")
    print("=" * 50)