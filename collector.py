"""
collector.py

Collects and prepares user interaction data (clicks, reading time,
answers to exercises) using pandas and SQLAlchemy.
"""

import datetime as dt

import pandas as pd
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()


# --------------------------------------------------------------------------- #
# ORM models
# --------------------------------------------------------------------------- #
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(80), unique=True, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    clicks = relationship("Click", back_populates="user")
    readings = relationship("ReadingTime", back_populates="user")
    answers = relationship("ExerciseAnswer", back_populates="user")


class Click(Base):
    __tablename__ = "clicks"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    element = Column(String(120), nullable=False)  # what was clicked
    page = Column(String(120))
    timestamp = Column(DateTime, default=dt.datetime.utcnow)

    user = relationship("User", back_populates="clicks")


class ReadingTime(Base):
    __tablename__ = "reading_times"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content_id = Column(String(120), nullable=False)
    seconds = Column(Float, nullable=False)  # time spent reading
    timestamp = Column(DateTime, default=dt.datetime.utcnow)

    user = relationship("User", back_populates="readings")


class ExerciseAnswer(Base):
    __tablename__ = "exercise_answers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    exercise_id = Column(String(120), nullable=False)
    answer = Column(String(500))
    is_correct = Column(Boolean, default=False)
    response_time = Column(Float)  # seconds to answer
    timestamp = Column(DateTime, default=dt.datetime.utcnow)

    user = relationship("User", back_populates="answers")


# --------------------------------------------------------------------------- #
# Collector / preparer
# --------------------------------------------------------------------------- #
class DataCollectionPrepare_Interaction:
    """Collect raw interaction events and prepare per-user feature tables."""

    def __init__(self, db_url="sqlite:///interactions.db", echo=False):
        self.engine = create_engine(db_url, echo=echo)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    # ---------------- collection ---------------- #
    def get_or_create_user(self, username):
        with self.Session() as s:
            user = s.query(User).filter_by(username=username).first()
            if not user:
                user = User(username=username)
                s.add(user)
                s.commit()
            return user.id

    def log_click(self, user_id, element, page=None, timestamp=None):
        with self.Session() as s:
            s.add(
                Click(
                    user_id=user_id,
                    element=element,
                    page=page,
                    timestamp=timestamp or dt.datetime.utcnow(),
                )
            )
            s.commit()

    def log_reading_time(self, user_id, content_id, seconds, timestamp=None):
        with self.Session() as s:
            s.add(
                ReadingTime(
                    user_id=user_id,
                    content_id=content_id,
                    seconds=seconds,
                    timestamp=timestamp or dt.datetime.utcnow(),
                )
            )
            s.commit()

    def log_answer(
        self,
        user_id,
        exercise_id,
        answer,
        is_correct,
        response_time=None,
        timestamp=None,
    ):
        with self.Session() as s:
            s.add(
                ExerciseAnswer(
                    user_id=user_id,
                    exercise_id=exercise_id,
                    answer=answer,
                    is_correct=is_correct,
                    response_time=response_time,
                    timestamp=timestamp or dt.datetime.utcnow(),
                )
            )
            s.commit()

    def bulk_load(self, records, kind):
        """records: list of dicts. kind in {'click','reading','answer'}."""
        model = {
            "click": Click,
            "reading": ReadingTime,
            "answer": ExerciseAnswer,
        }[kind]
        with self.Session() as s:
            s.bulk_insert_mappings(model, records)
            s.commit()

    # ---------------- loading to pandas ---------------- #
    def _read(self, model):
        with self.Session() as s:
            return pd.read_sql(s.query(model).statement, self.engine)

    def load_clicks(self):
        return self._read(Click)

    def load_readings(self):
        return self._read(ReadingTime)

    def load_answers(self):
        return self._read(ExerciseAnswer)

    # ---------------- preparation ---------------- #
    def prepare(self):
        clicks = self.load_clicks()
        readings = self.load_readings()
        answers = self.load_answers()

        for df in (clicks, readings, answers):
            if not df.empty:
                df["timestamp"] = pd.to_datetime(df["timestamp"])

        # Aggregate per user
        click_agg = (
            clicks.groupby("user_id").size().rename("total_clicks")
            if not clicks.empty
            else pd.Series(dtype=int, name="total_clicks")
        )

        read_agg = (
            readings.groupby("user_id")["seconds"].agg(
                total_reading_seconds="sum",
                avg_reading_seconds="mean",
            )
            if not readings.empty
            else pd.DataFrame(
                columns=["total_reading_seconds", "avg_reading_seconds"]
            )
        )

        if not answers.empty:
            ans_agg = answers.groupby("user_id").agg(
                total_answers=("id", "count"),
                correct_answers=("is_correct", "sum"),
                avg_response_time=("response_time", "mean"),
            )
            ans_agg["accuracy"] = (
                ans_agg["correct_answers"] / ans_agg["total_answers"]
            )
        else:
            ans_agg = pd.DataFrame(
                columns=[
                    "total_answers",
                    "correct_answers",
                    "avg_response_time",
                    "accuracy",
                ]
            )

        features = (
            pd.DataFrame(click_agg)
            .join(read_agg, how="outer")
            .join(ans_agg, how="outer")
            .fillna(0)
        )
        features.index.name = "user_id"
        return features.reset_index()
