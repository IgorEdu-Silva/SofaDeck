from .leveldb import Database, Table, read_log


class SharedDatabase(Database):
    def __init__(self, folder):
        self.tables = [Table(path) for path in sorted(folder.glob("*.ldb"))]
        self.logs = []
        for path in sorted(folder.glob("*.log")):
            try:
                self.logs.append(read_log(path))
            except PermissionError:
                continue
