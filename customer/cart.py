# cart.py
from decimal import Decimal
from restaurant.models import Food

MAX_QUANTITY_PER_ITEM = 20
MAX_UNIQUE_ITEMS = 15

class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            cart = self.session['cart'] = {}
        self.cart = cart

    def add(self, food, quantity=1, update_quantity=False):
        """
        Add a food item to the cart or update its quantity.
        Returns a tuple (success: bool, message: str).
        """
        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            return False, 'Invalid quantity specified.'

        if quantity < 1:
            return False, 'Quantity must be at least 1.'

        food_id = str(food.id)

        # Prevent mixing items from different restaurants in a single order
        if self.cart and food_id not in self.cart:
            existing_ids = list(self.cart.keys())
            existing_food = Food.objects.filter(id__in=existing_ids).select_related('category__menu__restaurant').first()
            if existing_food and existing_food.category.menu.restaurant_id != food.category.menu.restaurant_id:
                return False, f'Your cart contains items from {existing_food.category.menu.restaurant.name}. Please clear your cart before ordering from another restaurant.'

        # Enforce unique-items limit
        if food_id not in self.cart and len(self.cart) >= MAX_UNIQUE_ITEMS:
            return False, f'Cart is full. You can only have {MAX_UNIQUE_ITEMS} different items in your cart.'

        if food_id not in self.cart:
            self.cart[food_id] = {'quantity': 0, 'price': str(food.food_price)}

        if update_quantity:
            new_quantity = quantity
        else:
            new_quantity = self.cart[food_id]['quantity'] + quantity

        capped = False
        if new_quantity > MAX_QUANTITY_PER_ITEM:
            new_quantity = MAX_QUANTITY_PER_ITEM
            capped = True

        self.cart[food_id]['quantity'] = new_quantity
        self.save()

        if capped:
            return False, f'Quantity capped at {MAX_QUANTITY_PER_ITEM} per item.'
        return True, 'Item added to cart.'

    def remove(self, food):
        """
        Remove a food item from the cart.
        """
        food_id = str(food.id)
        if food_id in self.cart:
            del self.cart[food_id]
            self.save()

    def save(self):
        """
        Save the cart in the session.
        """
        self.session.modified = True

    def __iter__(self):
        """
        Iterate over the items in the cart and get the food items from the database.
        """
        food_ids = self.cart.keys()
        foods = Food.objects.filter(id__in=food_ids)
        cart = {k: v.copy() for k, v in self.cart.items()}
        for food in foods:
            cart[str(food.id)]['food'] = food
        for item in cart.values():
            if 'food' not in item:
                continue
            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']
            yield item

    def __len__(self):
        """
        Get the total number of items in the cart.
        """
        return sum(item['quantity'] for item in self.cart.values())

    def get_total_price(self):
        """
        Calculate the total price of all items in the cart.
        """
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    def clear(self):
        """
        Remove all items from the cart.
        """
        del self.session['cart']
        self.save()
