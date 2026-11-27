from sqlalchemy import create_engine, select, Column, ForeignKey, Table
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship, selectinload

from model.contact import Contact
from model.group import Group


class AlchemyOrm:
    class Base(DeclarativeBase):
        pass

    address_in_groups = Table(
        "address_in_groups",
        Base.metadata,
        Column("id", ForeignKey("addressbook.id"), primary_key=True),
        Column("group_id", ForeignKey("group_list.group_id"), primary_key=True)
    )

    class ORMGroup(Base):
        __tablename__ = 'group_list'
        group_id: Mapped[int] = mapped_column(primary_key=True)
        group_name: Mapped[str] = mapped_column(default='')
        group_header: Mapped[str] = mapped_column(default='')
        group_footer: Mapped[str] = mapped_column(default='')
        contacts: Mapped[set["ORMContact"]] = relationship(
            secondary="address_in_groups", back_populates="groups"
        )

    class ORMContact(Base):
        __tablename__ = 'addressbook'
        id: Mapped[int] = mapped_column(primary_key=True)
        firstname: Mapped[str] = mapped_column(default='')
        lastname: Mapped[str] = mapped_column(default='')
        address: Mapped[str] = mapped_column(default='')
        mobile: Mapped[str] = mapped_column(default='')
        email: Mapped[str] = mapped_column(default='')
        deprecated: Mapped[str] = mapped_column(default='')
        groups: Mapped[set["ORMGroup"]] = relationship(
            secondary="address_in_groups", back_populates="contacts"
        )


    def __init__(self, host, database, user, password):
        url = URL.create(
            'mysql+pymysql',
            username=user,
            password=password,
            host=host,
            database=database,
            query={'charset': 'utf8mb4'},
        )
        self.engine = create_engine(url, echo=True)
        self.Session = sessionmaker(self.engine)

    def convert_groups_to_model(self, groups):
        def convert_group_to_model(group):
            return Group(id=str(group.group_id), name=group.group_name, header=group.group_header,
                         footer=group.group_footer)

        return list(map(convert_group_to_model, groups))

    def get_groups(self):
        with self.Session() as session:
            groups = session.scalars(select(self.ORMGroup)).all()
            return self.convert_groups_to_model(groups)

    def convert_contacts_to_model(self, contacts):
        def convert_contact_to_model(contact):
            return Contact(id=contact.id, firstname=contact.firstname, lastname=contact.lastname,
                           address=contact.address, mobilephone=contact.mobile, email_1=contact.email)
        return list(map(convert_contact_to_model, contacts))

    def get_contacts(self):
        with self.Session() as session:
            contacts = session.scalars(select(self.ORMContact).where(
                self.ORMContact.deprecated == "0000-00-00 00:00:00"
            )).all()
        return self.convert_contacts_to_model(contacts)

    def get_contacts_in_group(self, group):
        with self.Session() as session:
            contacts = session.scalars(select(self.ORMContact).where(
                self.ORMContact.groups.any(self.ORMGroup.group_id == int(group.id)),
                self.ORMContact.deprecated == "0000-00-00 00:00:00")).all()
            return self.convert_contacts_to_model(contacts)
