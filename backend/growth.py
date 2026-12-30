"""Both callers already hold the SQLite write lock in their transaction."""
import tomllib
from datetime import timedelta
from pathlib import Path

from pydantic import BaseModel, Field, NonNegativeInt, model_validator
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert

from .models import daily_growth, relationship


class Tier(BaseModel, strict=True, extra='forbid'):
    threshold: NonNegativeInt
    points: NonNegativeInt


class Stages(BaseModel, strict=True, extra='forbid'):
    initial: NonNegativeInt
    familiar: NonNegativeInt
    close: NonNegativeInt
    attuned: NonNegativeInt

    @model_validator(mode='after')
    def validate_thresholds(self):
        if not (0 == self.initial < self.familiar < self.close < self.attuned):
            raise ValueError('相处阶段门槛须从 0 开始严格递增')
        return self

    def select(self, familiarity: int) -> str:
        for name, minimum in reversed(self.model_dump().items()):
            if familiarity >= minimum:
                return name
        raise ValueError('亲近度不能为负数')


class Rules(BaseModel, strict=True, extra='forbid'):
    stages: Stages
    utc_offset_hours: int = Field(ge=-12, le=14)
    daily_cap: NonNegativeInt
    first_turn_bonus: NonNegativeInt
    cooldown_seconds: NonNegativeInt
    shared_bonus: NonNegativeInt
    min_importance: int = Field(ge=1, le=5)
    tiers: list[Tier] = Field(min_length=1)

    @model_validator(mode='after')
    def validate_curve(self):
        if self.tiers[0].threshold != 0 or any(
            a.threshold >= b.threshold or a.points < b.points
            for a, b in zip(self.tiers, self.tiers[1:])
        ):
            raise ValueError('成长门槛须从 0 递增，奖励不能随档位增加')
        return self

    def turn_points(self, familiarity):
        return next(t.points for t in reversed(self.tiers) if familiarity >= t.threshold)


with Path(__file__).with_suffix('.toml').open('rb') as file:
    rules = Rules.model_validate(tomllib.load(file))


def award_in(db, at, *, shared=False):
    """Use UTC message timestamps, including for summaries completed days later."""
    day = (at + timedelta(hours=rules.utc_offset_hours)).date().isoformat()
    row = db.execute(select(daily_growth).where(daily_growth.c.day == day)).first()
    earned = row.points if row else 0
    last = row.last_counted_turn if row else None
    if earned >= rules.daily_cap:
        return
    if shared:
        reward = rules.shared_bonus
    else:
        if last and (at - last).total_seconds() < rules.cooldown_seconds:
            return
        reward = rules.turn_points(db.scalar(select(relationship.c.familiarity)))
        if last is None:
            reward += rules.first_turn_bonus
        last = at
    gain = min(reward, rules.daily_cap - earned)
    values = dict(points=earned + gain, last_counted_turn=last)
    db.execute(insert(daily_growth).values(day=day, **values).on_conflict_do_update(
        index_elements=['day'], set_=values))
    db.execute(update(relationship).where(relationship.c.id == 1).values(
        familiarity=relationship.c.familiarity + gain))
