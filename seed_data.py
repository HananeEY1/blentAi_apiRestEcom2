print(">>> seed_data.py : script lancé")

from dotenv import load_dotenv

from app import create_app
from app.extensions import db
from app.models import User, Category, Product


def seed():
    print(">>> seed() : début")

    with create_app().app_context():
        print(">>> Suppression et recréation des tables...")
        db.drop_all()
        db.create_all()

        # Utilisateurs
        print(">>> Création des utilisateurs...")
        admin = User(email="admin@digimarket.com", full_name="Admin Digi", role="admin")
        admin.set_password("admin123")

        client = User(email="client@digimarket.com", full_name="Client Test", role="client")
        client.set_password("client123")

        db.session.add_all([admin, client])

        # Catégories
        print(">>> Création des catégories...")
        pc_portable = Category(name="PC Portables", description="Ordinateurs portables")
        pc_gamer = Category(name="PC Gamer", description="Machines gaming")
        accessoires = Category(name="Accessoires", description="Sacs, souris, claviers...")
        db.session.add_all([pc_portable, pc_gamer, accessoires])
        db.session.flush()

        # Produits
        print(">>> Création des produits...")
        products = [
            Product(
                name="MSI Pro 16 Flex",
                description="PC portable tactile 15.6 pouces",
                price=499.0,
                stock=20,
                category=pc_portable,
            ),
            Product(
                name="Asus TUF Gaming F15",
                description="PC portable gamer 15.6 pouces",
                price=899.0,
                stock=15,
                category=pc_gamer,
            ),
            Product(
                name="Logitech G Pro Clavier",
                description="Clavier mécanique pour gamer",
                price=129.0,
                stock=30,
                category=accessoires,
            ),
            Product(
                name="UGreen Souris sans fil",
                description="Souris ergonomique",
                price=49.99,
                stock=50,
                category=accessoires,
            ),
        ]
        db.session.add_all(products)
        db.session.commit()

        print(">>> Base initialisée avec données de test ✔")


if __name__ == "__main__":
    print(">>> Appel de seed()")
    load_dotenv()
    seed()
    print(">>> seed_data.py : fin")
