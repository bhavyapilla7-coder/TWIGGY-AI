import './App.css'
import { useEffect, useState } from 'react'

const API_BASE_URL =
  import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function App() {
  const [restaurants, setRestaurants] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedRestaurant, setSelectedRestaurant] = useState(null)
  const [menu, setMenu] = useState([])
  const [cart, setCart] = useState([])
  const [showCart, setShowCart] = useState(false)
  const [orderPreview, setOrderPreview] = useState(null)
  const [orderSuccess, setOrderSuccess] = useState(null)
  const [trackingInfo, setTrackingInfo] = useState(null)

  const [chatMessages, setChatMessages] = useState([
    {
      role: 'assistant',
      content:
        "Hey! 👋 Welcome to Twiggy AI! I'm your personal food assistant. Ask me for restaurant recommendations, dishes, or help with your order! 🍽️"
    }
  ])

  const [chatInput, setChatInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)

  // Fetch restaurants
  useEffect(() => {
    fetch(`${API_BASE_URL}/restaurants`)
      .then(response => {
        if (!response.ok) {
          throw new Error('Could not fetch restaurants')
        }
        return response.json()
      })
      .then(data => {
        setRestaurants(data)
        setLoading(false)
      })
      .catch(error => {
        console.error('Error fetching restaurants:', error)
        setLoading(false)
      })
  }, [])

  // Fetch restaurant menu
  const fetchMenu = async (restaurant) => {
    setSelectedRestaurant(restaurant)
    setMenu([])

    try {
      const response = await fetch(
        `${API_BASE_URL}/restaurants/${restaurant.id}/menu`
      )

      if (!response.ok) {
        throw new Error('Could not fetch menu')
      }

      const data = await response.json()
      setMenu(data)

    } catch (error) {
      console.error('Error fetching menu:', error)
    }
  }

  // Add dish to cart
  const addToCart = async (dish) => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/cart/add?item_id=${dish.id}&quantity=1`,
        {
          method: 'POST'
        }
      )

      const data = await response.text()

      if (!response.ok) {
        throw new Error(data)
      }

      alert(data)

    } catch (error) {
      console.error('Error adding to cart:', error)
      alert('Could not add item to cart.')
    }
  }

  // Fetch cart
  const fetchCart = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/cart`)

      if (!response.ok) {
        throw new Error('Could not fetch cart')
      }

      const data = await response.json()

      setCart(data)
      setShowCart(true)

    } catch (error) {
      console.error('Error fetching cart:', error)
    }
  }

  // Remove item from cart
  const removeFromCart = async (itemId) => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/cart/remove/${itemId}`,
        {
          method: 'DELETE'
        }
      )

      const data = await response.text()

      if (!response.ok) {
        throw new Error(data)
      }

      alert(data)

      fetchCart()

    } catch (error) {
      console.error('Error removing item:', error)
    }
  }

  // Update quantity
  const updateQuantity = async (itemId, quantity) => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/cart/update/${itemId}?quantity=${quantity}`,
        {
          method: 'PUT'
        }
      )

      const data = await response.text()

      if (!response.ok) {
        throw new Error(data)
      }

      console.log(data)

      fetchCart()

    } catch (error) {
      console.error('Error updating quantity:', error)
    }
  }

  // Preview order
  const previewOrder = async () => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/orders/preview`
      )

      if (!response.ok) {
        throw new Error('Could not preview order')
      }

      const data = await response.json()

      setOrderPreview(data)
      console.log('Order Preview:', data)

    } catch (error) {
      console.error('Error previewing order:', error)
    }
  }

  // Confirm order
  const confirmOrder = async () => {
    const userConfirmed = window.confirm(
      'Are you sure you want to place this order?'
    )

    if (!userConfirmed) {
      alert('Order cancelled!')
      return
    }

    try {
      const response = await fetch(
        `${API_BASE_URL}/orders/confirm?confirmed=true`,
        {
          method: 'POST'
        }
      )

      if (!response.ok) {
        throw new Error('Order could not be placed')
      }

      const ordersResponse = await fetch(
        `${API_BASE_URL}/orders`
      )

      if (!ordersResponse.ok) {
        throw new Error('Could not fetch orders')
      }

      const orders = await ordersResponse.json()
      const latestOrder = orders[orders.length - 1]

      setOrderSuccess(latestOrder)
      setOrderPreview(null)

      fetchCart()

    } catch (error) {
      console.error('Error confirming order:', error)
    }
  }

  // Track order
  const trackOrder = async (orderId) => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/orders/${orderId}/track`
      )

      if (!response.ok) {
        throw new Error('Could not track order')
      }

      const data = await response.json()
      setTrackingInfo(data)

    } catch (error) {
      console.error('Error tracking order:', error)
      alert('Could not track your order.')
    }
  }

  // Automatically refresh tracking
  useEffect(() => {
    if (!orderSuccess) return

    const refreshTracking = async () => {
      console.log('Refreshing order tracking...')

      try {
        const response = await fetch(
          `${API_BASE_URL}/orders/${orderSuccess.order_id}/track`
        )

        if (!response.ok) {
          throw new Error('Tracking request failed')
        }

        const data = await response.json()
        setTrackingInfo(data)

      } catch (error) {
        console.error('Automatic tracking error:', error)
      }
    }

    refreshTracking()

    const interval = setInterval(refreshTracking, 10000)

    return () => clearInterval(interval)

  }, [orderSuccess])

  // Send chat message
  const sendChatMessage = async () => {
    const message = chatInput.trim()

    if (!message || chatLoading) return

    setChatMessages(prev => [
      ...prev,
      { role: 'user', content: message }
    ])

    setChatInput('')
    setChatLoading(true)

    try {
      const response = await fetch(
        `${API_BASE_URL}/chat?query=${encodeURIComponent(message)}`
      )

      if (!response.ok) {
        throw new Error('Chat request failed')
      }

      const data = await response.json()

      let reply = data.message || ''

      // Order information
      if (data.order_id) {
        reply += `\n\n📦 Order ID: ${data.order_id}`
        reply += `\nStatus: ${data.status}`
      }

      // Cart items
      if (Array.isArray(data.items)) {
        reply += '\n\n'

        data.items.forEach(item => {
          reply += `🍽️ ${item.name || item.dish_name}\n`
          reply += `Quantity: ${item.quantity}\n`
          reply += `Price: ₹${item.price}\n`
          reply += `Subtotal: ₹${item.price * item.quantity}\n\n`
        })

        const total = data.items.reduce(
          (sum, item) => sum + item.price * item.quantity,
          0
        )

        reply += `🛒 Total: ₹${total}`
      }

      // Recommendations
      if (Array.isArray(data.results)) {
        const recommendationText = data.results.map(item => {

          // Restaurant recommendations
          if (item.name && item.cuisine && !item.restaurant_name) {
            return [
              `🍽️ ${item.name}\n`,
              `Cuisine: ${item.cuisine}\n`,
              `⭐ Rating: ${item.rating ?? item.restaurant_rating ?? 'Not available'}\n`,
              `Average Price: ₹${item.price ?? 'Not available'}\n`
            ].join('')
          }

          // Dish recommendations
          if (item.name && item.price !== undefined) {

            const vegetarianStatus =
              item.veg_type === 'veg'
                ? 'Yes'
                : item.veg_type === 'nonveg'
                ? 'No'
                : item.veg_type === 'egg'
                ? 'Contains Egg'
                : typeof item.is_vegetarian === 'boolean'
                ? item.is_vegetarian ? 'Yes' : 'No'
                : 'Not verified'

            const veganStatus =
              item.vegan_verified === 1
                ? 'Verified'
                : item.vegan_verified === 0
                ? 'Not vegan'
                : 'Not verified'

            const jainStatus =
              item.jain_friendly === 1
                ? 'Yes'
                : item.jain_friendly === 0
                ? 'No'
                : 'Not verified'

            const ingredients =
              Array.isArray(item.ingredients)
                ? item.ingredients.join(', ')
                : 'Not available'

            const allergenInformation =
              item.allergen_information ||
              (
                Array.isArray(item.allergens) && item.allergens.length > 0
                  ? `Listed allergens: ${item.allergens.join(', ')}`
                  : 'Unavailable - not verified'
              )

            return [
              `🍴 ${item.name}\n`,
              `💰 Price: ₹${item.price}\n`,
              `🏪 Restaurant: ${item.restaurant_name || 'Not specified'}\n`,
              `📍 City: ${item.city || 'Not available'}\n`,
              `🌱 Vegetarian: ${vegetarianStatus}\n`,
              `🥗 Vegan: ${veganStatus}\n`,
              `🪷 Jain-friendly: ${jainStatus}\n`,
              `🥘 Ingredients: ${ingredients}\n`,
              `🌶️ Spice Level: ${item.spice_level ?? 'Not available'}\n`,
              `⏱️ Preparation Time: ${
                item.prep_minutes != null
                  ? `${item.prep_minutes} minutes`
                  : 'Not available'
              }\n`,
              `⭐ Rating: ${item.rating ?? 'Not available'}\n`,
              `⚠️ Allergen information: ${allergenInformation}\n`
            ].join('')
          }

          return JSON.stringify(item, null, 2)

        }).join('\n\n')

        if (recommendationText) {
          reply += '\n\n' + recommendationText
        }
      }

      setChatMessages(prev => [
        ...prev,
        { role: 'assistant', content: reply }
      ])

    } catch (error) {
      console.error('Chat error:', error)

      setChatMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: 'Sorry! Twiggy is temporarily unavailable.'
        }
      ])

    } finally {
      setChatLoading(false)
    }
  }

  return (
    <div className="app">

      {/* Navigation */}
      <nav className="navbar">
        <h1>🍃 Twiggy AI</h1>

        <div className="nav-links">
          <a href="#home">Home</a>
          <a href="#restaurants">Restaurants</a>
          <a href="#about">About</a>

          <button className="cart-button" onClick={fetchCart}>
            🛒 My Cart
          </button>
        </div>
      </nav>

      {/* Hero */}
      <section className="hero" id="home">
        <div className="hero-content">
          <p className="tagline">YOUR PERSONAL AI FOOD ASSISTANT</p>

          <h2>Good food.<br />Smart choices.</h2>

          <p>
            Tell Twiggy what you're craving.
            Let AI find the perfect food for you!
          </p>

          <button
            className="explore-button"
            onClick={() => {
              document.getElementById('restaurants')?.scrollIntoView({
                behavior: 'smooth'
              })
            }}
          >
            Explore Food 🍽️
          </button>
        </div>

        <div className="hero-image">
          🍕 🥗 🍔
          <h3>What are you craving today?</h3>
        </div>
      </section>

      {/* Restaurants */}
      <section className="restaurants-section" id="restaurants">
        <h2>Explore Our Restaurants 🍽️</h2>

        {loading ? (
          <p>Loading restaurants...</p>
        ) : restaurants.length === 0 ? (
          <p>No restaurants available.</p>
        ) : (
          <div className="restaurant-cards">
            {restaurants.map(restaurant => (
              <div
                className="restaurant-card"
                key={restaurant.id}
                onClick={() => fetchMenu(restaurant)}
                style={{ cursor: 'pointer' }}
              >
                <h3>{restaurant.name}</h3>
                <p>🍴 {restaurant.cuisine}</p>
                <p>⭐ {restaurant.rating}</p>
                <p>Starting price: ₹{restaurant.price}</p>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Restaurant Menu */}
      {selectedRestaurant && (
        <section className="menu-section">
          <h2>Menu – {selectedRestaurant.name} 🍽️</h2>

          {menu.length === 0 ? (
            <p>No dishes available.</p>
          ) : (
            <div className="menu-cards">
              {menu.map(dish => (
                <div className="menu-card" key={dish.id}>
                  <h3>{dish.name}</h3>
                  <p>💰 ₹{dish.price}</p>

                  <p>
                    {dish.veg_type === 'veg'
                      ? '🥬 Vegetarian'
                      : dish.veg_type === 'egg'
                      ? '🥚 Contains Egg'
                      : dish.veg_type === 'nonveg'
                      ? '🍗 Non-Vegetarian'
                      : '⚠️ Category unavailable'}
                  </p>

                  <button onClick={() => addToCart(dish)}>
                    🛒 Add to Cart
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Order Success */}
      {orderSuccess && (
        <section className="menu-section order-summary">
          <h2>🎉 Order Placed Successfully!</h2>

          <h3>Order ID: #{orderSuccess.order_id}</h3>

          <p>Status: {orderSuccess.status}</p>

          <button
            className="explore-button"
            onClick={() => trackOrder(orderSuccess.order_id)}
          >
            📦 Track My Order
          </button>

          {trackingInfo && (
            <div className="tracking-section">
              <h3>📦 Your Order Progress</h3>

              {[
                'Order placed',
                'Preparing',
                'Out for Delivery',
                'Delivered'
              ].map((stage, index) => {
                const stages = [
                  'Order placed',
                  'Preparing',
                  'Out for Delivery',
                  'Delivered'
                ]

                const currentIndex = stages.indexOf(trackingInfo.status)

                return (
                  <div
                    className={
                      index <= currentIndex
                        ? 'tracking-step active'
                        : 'tracking-step'
                    }
                    key={stage}
                  >
                    <span>{index + 1}</span>
                    <p>{stage}</p>
                  </div>
                )
              })}

              <p>Current Status: {trackingInfo.status}</p>
            </div>
          )}

          <h3>Order Details</h3>

          {orderSuccess.items.map((item, index) => (
            <div className="order-item" key={index}>
              <div>
                <h3>{item.dish_name}</h3>
                <p>₹{item.price} × {item.quantity}</p>
              </div>

              <strong>₹{item.price * item.quantity}</strong>
            </div>
          ))}

          <div className="order-total">
            <h3>Total Paid</h3>

            <h2>
              ₹{orderSuccess.items.reduce(
                (total, item) => total + item.price * item.quantity,
                0
              )}
            </h2>
          </div>

          <p>Thank you for ordering with Twiggy! 💚</p>
        </section>
      )}

      {/* Order Preview */}
      {orderPreview && (
        <section className="menu-section order-summary">
          <h2>📋 Review Your Order</h2>

          <p>{orderPreview.message}</p>

          <div className="order-items">
            {orderPreview.items.map(item => (
              <div className="order-item" key={item.item_id}>
                <div>
                  <h3>{item.name}</h3>
                  <p>₹{item.price} × {item.quantity}</p>
                </div>

                <strong>₹{item.price * item.quantity}</strong>
              </div>
            ))}
          </div>

          <div className="order-total">
            <h3>Total Amount</h3>
            <h2>₹{orderPreview.total}</h2>
          </div>

          <p>⚠️ Please review your order before confirming.</p>

          <button
            className="explore-button"
            onClick={() => {
              setOrderPreview(null)
              setShowCart(true)
            }}
          >
            ← Back to Cart
          </button>

          <button
            className="explore-button"
            onClick={confirmOrder}
          >
            Confirm Order ✅
          </button>
        </section>
      )}

      {/* Shopping Cart */}
      {showCart && (
        <section className="menu-section">
          <h2>🛒 Your Shopping Cart</h2>

          {cart.length === 0 ? (
            <p>Your cart is empty!</p>
          ) : (
            <>
              <div className="menu-cards">
                {cart.map(item => (
                  <div className="menu-card" key={item.item_id}>
                    <h3>{item.name}</h3>

                    <p>Price: ₹{item.price}</p>

                    <div className="quantity-controls">
                      <button
                        onClick={() =>
                          updateQuantity(item.item_id, item.quantity - 1)
                        }
                        disabled={item.quantity <= 1}
                      >
                        ➖
                      </button>

                      <span>{item.quantity}</span>

                      <button
                        onClick={() =>
                          updateQuantity(item.item_id, item.quantity + 1)
                        }
                      >
                        ➕
                      </button>
                    </div>

                    <p>
                      Subtotal: ₹{item.price * item.quantity}
                    </p>

                    <button onClick={() => removeFromCart(item.item_id)}>
                      🗑️ Remove
                    </button>
                  </div>
                ))}
              </div>

              <h3 className="cart-total">
                Total Amount: ₹
                {cart.reduce(
                  (total, item) => total + item.price * item.quantity,
                  0
                )}
              </h3>

              <button
                className="explore-button"
                onClick={previewOrder}
              >
                Proceed to Checkout 🛍️
              </button>
            </>
          )}
        </section>
      )}

      {/* Features */}
      <section className="features" id="about">
        <h2>Why choose Twiggy?</h2>

        <div className="feature-cards">
          <div className="card">
            <span>🤖</span>
            <h3>AI Recommendations</h3>
            <p>Discover food based on your preferences.</p>
          </div>

          <div className="card">
            <span>🥗</span>
            <h3>Smart Food Filters</h3>
            <p>Find vegetarian, vegan and budget-friendly dishes.</p>
          </div>

          <div className="card">
            <span>🛒</span>
            <h3>Easy Ordering</h3>
            <p>Add dishes to your cart and preview your order.</p>
          </div>
        </div>
      </section>

      {/* Twiggy AI Chat */}
      <section className="chat-section" id="chat">
        <div className="chat-heading">
          <h2>💬 Chat with Twiggy AI</h2>

          <button
            className="clear-chat-button"
            onClick={() => setChatMessages([
              {
                role: 'assistant',
                content:
                  "Hey! 👋 Welcome to Twiggy AI! I'm your personal food assistant. Ask me for restaurant recommendations, dishes, or help with your order! 🍽️"
              }
            ])}
          >
            Clear Chat 🗑️
          </button>
        </div>

        <p>Your personal AI food assistant!</p>

        <div className="chat-box">
          <div className="chat-messages">
            {chatMessages.map((msg, index) => (
              <div
                key={index}
                className={`chat-message ${msg.role}`}
              >
                <strong>
                  {msg.role === 'user' ? 'You' : 'Twiggy'}:
                </strong>

                <p>{msg.content}</p>
              </div>
            ))}

            {chatLoading && (
              <p className="chat-loading">
                Twiggy is thinking...
              </p>
            )}
          </div>

          <div className="chat-input-area">
            <input
              type="text"
              placeholder="Ask Twiggy anything about food..."
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') sendChatMessage()
              }}
            />

            <button
              onClick={sendChatMessage}
              disabled={chatLoading || !chatInput.trim()}
            >
              {chatLoading ? 'Sending...' : 'Send ➤'}
            </button>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer>
        <p>Made with 💚 by Twiggy AI</p>
      </footer>

    </div>
  )
}

export default App