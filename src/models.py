from sqlalchemy import Column, Integer, String, Text, Date
from sqlalchemy.ext.declarative import declarative_base
import hashlib


Base = declarative_base()


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    court_name = Column(String(255), nullable=False)
    case_number = Column(String(100), nullable=True)
    case_proc = Column(String(100), nullable=True)
    registration_date = Column(Date, nullable=True)
    judge = Column(String(255), nullable=True)
    judges = Column(Text, nullable=True)
    participants = Column(Text, nullable=True)
    stage_date = Column(Date, nullable=True)
    stage_name = Column(String(255), nullable=True)
    cause_result = Column(Text, nullable=True)
    cause_dep = Column(Text, nullable=True)
    type = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)

    row_hash = Column(String(64), unique=True, nullable=False)

    def compute_hash(self):
        s = (
            str(self.court_name)
            + str(self.case_number)
            + str(self.case_proc)
            + str(self.registration_date)
            + str(self.judge)
            + str(self.judges)
            + str(self.participants)
            + str(self.stage_date)
            + str(self.stage_name)
            + str(self.cause_result)
            + str(self.cause_dep)
            + str(self.type)
            + str(self.description)
        )
        return hashlib.sha256(s.encode("utf-8")).hexdigest()