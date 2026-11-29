from datetime import time
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from restaurant.models import Restaurant, Menu, Category, Food
from customer.models import Customer
from customer.cart import MAX_QUANTITY_PER_ITEM, MAX_UNIQUE_ITEMS


class FoodManiaBugFixAndUITests(TestCase):
    def setUp(self):
        self.client = Client()
        self.rest1 = Restaurant.objects.create(
            name='Spice Garden',
            email='spice@example.com',
            address='123 Main Street',
            contact='9876543210',
            opening_time=time(9, 0),
            closing_time=time(22, 0),
            gst_number='GST123',
            fssai_number='FSSAI123',
            owner_name='Owner One',
            owner_phone_no='9876543210',
            owner_email='owner1@example.com',
            pan_number='PAN123',
            bank_name='Test Bank',
            account_number='123456',
            ifsc_code='TEST0001',
            username='spice_admin',
            password='secret',
        )
        self.rest2 = Restaurant.objects.create(
            name='Pizza Hub',
            email='pizza@example.com',
            address='456 Oak Avenue',
            contact='9876543211',
            opening_time=time(10, 0),
            closing_time=time(23, 0),
            gst_number='GST456',
            fssai_number='FSSAI456',
            owner_name='Owner Two',
            owner_phone_no='9876543211',
            owner_email='owner2@example.com',
            pan_number='PAN456',
            bank_name='Test Bank',
            account_number='654321',
            ifsc_code='TEST0002',
            username='pizza_admin',
            password='secret',
        )
        menu1 = Menu.objects.create(restaurant=self.rest1, menu_name='Main Menu')
        cat1 = Category.objects.create(menu=menu1, category_name='Mains')
        self.foods = [
            Food.objects.create(
                category=cat1,
                food_name=f'Dish {i}',
                food_price=Decimal('100.00'),
                food_type='VEG',
                description='Tasty dish',
            )
            for i in range(MAX_UNIQUE_ITEMS + 2)
        ]

        menu2 = Menu.objects.create(restaurant=self.rest2, menu_name='Pizza Menu')
        cat2 = Category.objects.create(menu=menu2, category_name='Pizzas')
        self.other_food = Food.objects.create(
            category=cat2,
            food_name='Margherita',
            food_price=Decimal('250.00'),
            food_type='VEG',
        )

    def test_cart_quantity_limit_enforced(self):
        food = self.foods[0]
        resp = self.client.post(reverse('cart_add', args=[food.id]), {'quantity': 25}, follow=True)
        self.assertEqual(resp.status_code, 200)
        cart = self.client.session.get('cart', {})
        self.assertEqual(cart[str(food.id)]['quantity'], MAX_QUANTITY_PER_ITEM)

    def test_cart_unique_items_limit_enforced(self):
        for i in range(MAX_UNIQUE_ITEMS):
            self.client.post(reverse('cart_add', args=[self.foods[i].id]), {'quantity': 1})
        self.client.post(reverse('cart_add', args=[self.foods[MAX_UNIQUE_ITEMS].id]), {'quantity': 1})
        cart = self.client.session.get('cart', {})
        self.assertEqual(len(cart), MAX_UNIQUE_ITEMS)

    def test_cart_cannot_mix_restaurants(self):
        self.client.post(reverse('cart_add', args=[self.foods[0].id]), {'quantity': 1})
        self.client.post(reverse('cart_add', args=[self.other_food.id]), {'quantity': 1})
        cart = self.client.session.get('cart', {})
        self.assertIn(str(self.foods[0].id), cart)
        self.assertNotIn(str(self.other_food.id), cart)

    def test_duplicate_username_signup_blocked(self):
        data = {
            'name': 'johndoe',
            'email': 'john@example.com',
            'ph': '9876543210',
            'add': '123 Test Street, City',
            'psw': 'password123',
        }
        self.client.post(reverse('login'), data)
        resp = self.client.post(reverse('login'), data)
        self.assertRedirects(resp, reverse('signup'))
        self.assertEqual(Customer.objects.filter(cname='johndoe').count(), 1)

    def test_pages_render_cleanly(self):
        for url in [
            reverse('index'),
            reverse('aboutus'),
            reverse('cart_detail'),
            reverse('login'),
            reverse('signup'),
            reverse('profile'),
            reverse('restaurant_detail', args=[self.rest1.id]),
            reverse('food_detail', args=[self.foods[0].id]),
            reverse('rest_login'),
            reverse('registration'),
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f'Failed to render {url}')
