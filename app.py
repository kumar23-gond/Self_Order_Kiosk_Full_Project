
from flask import Flask, flash, render_template, request, redirect, session,url_for
import mysql.connector
#from utils import send_sms_notification

from datetime import datetime


app = Flask(__name__)
app.secret_key = 'kiosk_secret'

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="12345678",
        database="self_order_kiosk"
    )
    
@app.route('/')
def index():
    return render_template("index.html")
    

@app.route('/menu')
def menu():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM menu_items")
    items = cur.fetchall()
    cur.close()
    return render_template("menu.html", items=items)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    db = get_db()
    cur = db.cursor()

    item_id = request.form['item_id']
    qty = int(request.form['quantity'])
    item_type = request.form.get('item_type', 'menu')
    cart = session.get('cart', {})
    cart[item_id] = cart.get(item_id, 0) + qty
    session['cart'] = cart
    qty = request.form.get('quantity' ,1)
    if item_type == 'menu':
        cur.execute("SELECT name FROM menu_items WHERE id = %s", (item_id,))
    else:
        cur.execute("SELECT name FROM offers WHERE id = %s", (item_id,))
    result = cur.fetchone()
    name = result[0] if result else "Item"

    
    flash(f" New item added to your cart!")
    return redirect(url_for('menu'))


@app.route('/cart')
def cart():
    db = get_db()
    cart = session.get('cart', {})
    items = []
    total = 0
    cur = db.cursor()
    for item_id, qty in cart.items():
        cur.execute("SELECT id, name, price FROM menu_items WHERE id=%s", (item_id,))
        item = cur.fetchone()
        if item:
            item_total = item[2] * qty
            total += item_total
            items.append({'id': item[0], 'name': item[1], 'price': item[2], 'qty': qty, 'total': item_total})
    cur.close()
    return render_template("cart.html", items=items, total=total)


@app.route('/offers')
def offers():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT id, name, category, price, image_url FROM offers")
    offer_items = cur.fetchall()
    return render_template('offers.html', offer_items=offer_items)


@app.route('/checkout')
def checkout():
    db = get_db()
    cart = session.get('cart', {})
    total = 0
    cur = db.cursor()
    cur.execute("INSERT INTO orders (total_price, order_time) VALUES (%s, %s)", (0, datetime.now()))
    order_id = cur.lastrowid
    for item_id, qty in cart.items():
        cur.execute("SELECT price FROM menu_items WHERE id=%s", (item_id,))
        price = cur.fetchone()[0]
        total += price * qty
        cur.execute("INSERT INTO order_items (order_id, item_id, quantity) VALUES (%s, %s, %s)", (order_id, item_id, qty))
    cur.execute("UPDATE orders SET total_price=%s WHERE id=%s", (total, order_id))
    db.commit()
    cur.close()
    session.pop('cart', None)
    return render_template("order_confirmed.html", order_id=order_id, total=total)


    

@app.route('/order_confirmed/<int:order_id>')
def order_confirmed(order_id):
    # Show order confirmation with Pay Now button
    return render_template('order_confirmed.html', order_id=order_id)





@app.route('/send_payment_sms/<int:order_id>', methods=['POST'])
def send_payment_sms(order_id):
    mobile_number = request.form.get('mobile_number')

    # Prepare your message
    message = f"Thank you for your order {order_id} at New Premium Caffe! Payment link: [Add your payment URL if needed]"

    # Send SMS
    send_sms_notification(mobile_number, message)

    flash("Payment link has been sent to your mobile number.")

    # Redirect to payment page or bill page:
    return redirect(url_for('generate_bill', order_id=order_id))







@app.route('/generate_bill/<int:order_id>')
def generate_bill(order_id):
    db = get_db()
    cur = db.cursor()

    # Fetch ordered items
    cur.execute("""
        SELECT menu_items.name, menu_items.price, order_items.quantity
        FROM order_items
        JOIN menu_items ON order_items.item_id = menu_items.id
        WHERE order_items.order_id = %s
    """, (order_id,))
    ordered_items = cur.fetchall()

    # Calculate total
    total = sum(item[1] * item[2] for item in ordered_items)

    # Fetch order time
    cur.execute("SELECT order_time FROM orders WHERE id = %s", (order_id,))
    order_time_result = cur.fetchone()
    order_time = order_time_result[0].strftime('%Y-%m-%d %H:%M:%S') if order_time_result else datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    return render_template(
        'bill.html',
        order_id=order_id,
        ordered_items=ordered_items,
        total=total,
        order_time=order_time
    )



if __name__ == '__main__':
    app.run(debug=True)
