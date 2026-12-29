from sqlalchemy import Column, Integer, MetaData, Table, Text

metadata = MetaData()
messages = Table('messages', metadata,
                 Column('id', Integer, primary_key=True),
                 Column('role', Text, nullable=False),
                 Column('content', Text, nullable=False),
                 Column('greeting_day', Text, unique=True))
