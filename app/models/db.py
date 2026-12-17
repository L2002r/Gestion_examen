import pymysql
from pymysql.cursors import DictCursor
from config import Config


class conexion:

    @classmethod
    def ejecutarSQL(self, sql, parametros=()):
        con = pymysql.connect(host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER,
                              passwd=Config.DB_PASSWORD, db=Config.DB_NAME, charset="utf8mb4",
                              cursorclass=DictCursor)
        try:
            with con.cursor() as cursor:
                rest = cursor.execute(sql, parametros)
                con.commit()
                if sql.strip().upper().startswith('SELECT'):
                    return cursor.fetchall()
                return rest
        finally:
            con.close()


def consultar(sql, params=()):
    return conexion.ejecutarSQL(sql, params)