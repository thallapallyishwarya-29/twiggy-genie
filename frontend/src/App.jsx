import { useEffect, useState } from 'react'
import './App.css'

const API_URL = (
  import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

function App() {
  const [restaurants, setRestaurants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [selectedRestaurant, setSelectedRestaurant] = useState(null)
  const [menu, setMenu] = useState([])
  const [menuLoading, setMenuLoading] = useState(false)
  const [menuError, setMenuError] = useState('')

  const [token, setToken] = useState(
    sessionStorage.getItem('twiggy_token') || ''
  )

  const [showProfile, setShowProfile] = useState(false)
  const [profileLoading, setProfileLoading] = useState(false)
  const [profileError, setProfileError] = useState('')
  const [pendingDish, setPendingDish] = useState(null)

  const [diet, setDiet] = useState('veg')
  const [allergens, setAllergens] = useState('')
  const [city, setCity] = useState('Bengaluru')
  const [budget, setBudget] = useState('500')

  const [cart, setCart] = useState(null)
  const [cartLoading, setCartLoading] = useState(false)
  const [cartError, setCartError] = useState('')
  const [showCart, setShowCart] = useState(false)

  const [wishlist, setWishlist] = useState([])
  const [showWishlist, setShowWishlist] = useState(false)

  const [orderPreview, setOrderPreview] = useState(null)
  const [orderResult, setOrderResult] = useState(null)
  const [orderLoading, setOrderLoading] = useState(false)
  const [orderError, setOrderError] = useState('')
  const [largeOrderStep, setLargeOrderStep] = useState(false)
  // Genie chat states
  const [chatInput, setChatInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)

  const [chatMessages, setChatMessages] = useState([
    {
      role: 'model',
      content: "Hello! 👋 I'm Genie, your AI food ordering assistant. Tell me what you're craving today!"
    }
  ])

  const [chatHistory, setChatHistory] = useState([])
  const [chatError, setChatError] = useState('')

  // Load restaurants
  useEffect(() => {
    fetch(`${API_URL}/restaurants`)
      .then(response => {
        if (!response.ok) throw new Error('Failed to load restaurants')
        return response.json()
      })
      .then(data => {
        setRestaurants(data.restaurants || [])
        setLoading(false)
      })
      .catch(err => {
        console.error(err)
        setError('Unable to connect to the restaurant service.')
        setLoading(false)
      })
  }, [])

  // Open restaurant menu
  const handleRestaurantClick = async (restaurant) => {
    setSelectedRestaurant(restaurant)
    setMenu([])
    setMenuLoading(true)
    setMenuError('')
    setShowCart(false)
    setShowWishlist(false)

    try {
      const response = await fetch(
        `${API_URL}/restaurants/${restaurant.id}/menu`
      )

      if (!response.ok) throw new Error('Unable to load menu')

      const data = await response.json()
      setMenu(data.menu || [])
    } catch (err) {
      console.error(err)
      setMenuError('Unable to load the menu. Please try again.')
    } finally {
      setMenuLoading(false)
    }
  }

  // Wishlist toggle
  const toggleWishlist = (dish) => {
    setWishlist(previous => {
      const alreadySaved = previous.some(item => item.id === dish.id)

      if (alreadySaved) {
        return previous.filter(item => item.id !== dish.id)
      }

      return [...previous, dish]
    })
  }

  const isWishlisted = (dishId) => {
    return wishlist.some(item => item.id === dishId)
  }

  // Create profile
  const createProfile = async (event) => {
    event.preventDefault()
    setProfileLoading(true)
    setProfileError('')

    try {
      const response = await fetch(`${API_URL}/api/eval/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          diet,
          allergens: allergens.split(',').map(item => item.trim()).filter(Boolean),
          city,
          budget: Number(budget)
        })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Profile creation failed')
      }

      sessionStorage.setItem('twiggy_token', data.token)
      setToken(data.token)
      setShowProfile(false)

      if (pendingDish) {
        await addDishToCart(pendingDish, data.token)
        setPendingDish(null)
      }
    } catch (err) {
      console.error(err)
      setProfileError(err.message)
    } finally {
      setProfileLoading(false)
    }
  }

  // Add dish to cart
  const addDishToCart = async (dish, authToken = token) => {
    if (!authToken) {
      setPendingDish(dish)
      setShowProfile(true)
      return
    }

    setCartError('')
    setCartLoading(true)

    try {
      const response = await fetch(
        `${API_URL}/cart/add?dish_id=${encodeURIComponent(dish.id)}&quantity=1`,
        {
          method: 'POST',
          headers: { Authorization: `Bearer ${authToken}` }
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to add dish')
      }

      alert(`${dish.name} added to your cart!`)
      await loadCart(authToken)
    } catch (err) {
      console.error(err)
      setCartError(err.message)
    } finally {
      setCartLoading(false)
    }
  }

  // Load cart
  const loadCart = async (authToken = token) => {
    if (!authToken) {
      setShowProfile(true)
      return
    }

    setCartLoading(true)
    setCartError('')

    try {
      const response = await fetch(`${API_URL}/cart/`, {
        headers: { Authorization: `Bearer ${authToken}` }
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to load cart')
      }

      setCart(data)
      setOrderPreview(null)
      setOrderResult(null)
      setShowCart(true)
      setShowWishlist(false)
      setSelectedRestaurant(null)
    } catch (err) {
      console.error(err)
      setCartError(err.message)
    } finally {
      setCartLoading(false)
    }
  }

  // Preview order
  const handleCheckout = async () => {
    setOrderLoading(true)
    setOrderError('')
    setOrderPreview(null)
    setOrderResult(null)

    try {
      const response = await fetch(`${API_URL}/orders/preview`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` }
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to preview order')
      }

      setOrderPreview(data)
    } catch (err) {
      console.error(err)
      setOrderError(err.message)
    } finally {
      setOrderLoading(false)
    }
  }

  // Place order after confirmation
  // Place order only after explicit confirmation
const handlePlaceOrder = async () => {
  if (!orderPreview?.confirmation_id) {
    setOrderError('Order confirmation details are missing. Please preview again.')
    return
  }

  // Orders above ₹2000 require a second confirmation
  if (Number(orderPreview.total_amount) > 2000 && !largeOrderStep) {
    setLargeOrderStep(true)
    return
  }

  setOrderLoading(true)
  setOrderError('')

  try {
    const params = new URLSearchParams({
      confirmation_id: orderPreview.confirmation_id,
      confirmed: 'true',
      confirm_large_order: String(Number(orderPreview.total_amount) > 2000)
    })

    const response = await fetch(
      `${API_URL}/orders/place?${params.toString()}`,
      {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` }
      }
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.detail || 'Unable to place order')
    }

    setOrderResult(data)
    setOrderPreview(null)
    setLargeOrderStep(false)

    const cartResponse = await fetch(`${API_URL}/cart/`, {
      headers: { Authorization: `Bearer ${token}` }
    })

    if (cartResponse.ok) {
      setCart(await cartResponse.json())
    }
  } catch (err) {
    console.error(err)
    setOrderError(err.message)
  } finally {
    setOrderLoading(false)
  }
}
  // Send message to Genie
    // Send message to Genie
  const sendChatMessage = async (event) => {
    event?.preventDefault()

    const message = chatInput.trim()

    if (!message || chatLoading) return

    // Chat requires an authenticated user profile
    if (!token) {
      setChatError('Please create your food profile before chatting with Genie.')
      setShowProfile(true)
      return
    }

    setChatError('')
    setChatLoading(true)
    setChatInput('')

    const updatedMessages = [
      ...chatMessages,
      { role: 'user', content: message }
    ]

    setChatMessages(updatedMessages)

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          message,
          history: chatHistory,
          confirm_order: false,
          confirmation_id: null,
          confirm_large_order: false
        })
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Genie could not process your message.'
        )
      }

      const reply = data.reply || 'Sorry, I could not generate a response.'

      setChatMessages(previous => [
        ...previous,
        {
          role: 'model',
          content: reply,
          toolTrace: data.tool_trace || []
        }
      ])

      setChatHistory(previous => [
        ...previous,
        { role: 'user', content: message },
        { role: 'model', content: reply }
      ])

    } catch (err) {
      console.error('Genie chat error:', err)

      setChatError(err.message || 'Unable to connect to Genie.')

      setChatMessages(previous => [
        ...previous,
        {
          role: 'model',
          content: 'Sorry! I encountered a problem. Please try again.'
        }
      ])
    } finally {
      setChatLoading(false)
    }
  }

   
  // Return to restaurant list
  const handleBack = () => {
    setSelectedRestaurant(null)
    setMenu([])
    setMenuError('')
    setShowCart(false)
    setShowWishlist(false)
    setOrderPreview(null)
    setOrderResult(null)
  }

  // Dish image
  const getDishImage = (dish) => {
    const name = dish.name.toLowerCase()

    if (name.includes("paneer") && name.includes("biryani"))
      return "/images/paneer-biryani.png"
    if (name.includes("egg") && name.includes("biryani"))
      return "/images/egg-biryani.png"
    if (name.includes("mutton") && name.includes("biryani"))
      return "/images/mutton-biryani.png"
    if (name.includes("veg") && name.includes("biryani"))
      return "/images/veg-biryani.png"
    if (name.includes("chicken") && name.includes("biryani"))
      return "/images/biryani.png"

    if (name.includes("chettinad"))
      return "/images/chettinad-chicken.png"
    if (name.includes("rava upma"))
      return "/images/rava-upma.png"
    if (name.includes("idli"))
      return "/images/idli-sambar.png"
    if (name.includes("medu vada"))
      return "/images/medu-vada.png"
    if (name.includes("lemon rice"))
      return "/images/lemon-rice.png"

    if (name.includes("manchurian"))
      return "/images/veg-manchurian.png"
    if (name.includes("kung pao"))
      return "/images/kung-pao-chicken.png"
    if (name.includes("chilli paneer"))
      return "/images/chilli-paneer.png"
    if (name.includes("schezwan"))
      return "/images/schezwan-fried-rice.png"
    if (name.includes("egg fried rice"))
      return "/images/egg-fried-rice.png"
    if (name.includes("hakka noodles"))
      return "/images/veg-hakka-noodles.png"

    if (name.includes("pav bhaji"))
      return "/images/pav-bhaji.png"
    if (name.includes("vada pav"))
      return "/images/vada-pav.png"
    if (name.includes("pani puri"))
      return "/images/pani-puri.png"
    if (name.includes("dabeli"))
      return "/images/dabeli.png"
    if (name.includes("bhel puri"))
      return "/images/bhel-puri.png"
    if (name.includes("kathi roll"))
      return "/images/chicken-kathi-roll.png"
    if (name.includes("sprouts chaat"))
      return "/images/sprouts-chaat.png"

    if (name.includes("paneer tikka salad"))
      return "/images/paneer-tikka-salad.png"
    if (name.includes("millet khichdi"))
      return "/images/millet-khichdi.png"
    if (name.includes("quinoa salad"))
      return "/images/quinoa-salad.png"
    if (name.includes("grilled chicken bowl"))
      return "/images/grilled-chicken-bowl.png"

    if (name.includes("rasmalai"))
      return "/images/rasmalai.png"
    if (name.includes("fruit custard"))
      return "/images/fruit-custard.png"
    if (name.includes("peanut chikki"))
      return "/images/peanut-chikki.png"
    if (name.includes("gulab jamun"))
      return "/images/gulab-jamun.png"
    if (name.includes("brownie"))
      return "/images/chocolate-brownie.png"

    if (name.includes("jeera rice"))
      return "/images/jeera-rice.png"
    if (name.includes("chole bhature"))
      return "/images/chole-bhature.png"
    if (name.includes("dal makhani"))
      return "/images/dal-makhani.png"
    if (name.includes("aloo paratha"))
      return "/images/aloo-paratha.png"
    if (name.includes("rogan josh"))
      return "/images/rogan-josh.png"
    if (name.includes("butter chicken"))
      return "/images/butter-chicken.png"
    if (name.includes("paneer butter masala"))
      return "/images/paneer-butter-masala.png"
    if (name.includes("kadai paneer"))
      return "/images/kadai-paneer.png"

    if (name.includes("dosa"))
      return "/images/dosa.png"
    if (name.includes("burger"))
      return "/images/burger.png"
    if (name.includes("pizza"))
      return "/images/pizza.png"
    if (name.includes("veg thali"))
      return "/images/veg-thali.png"
    if (name.includes("fish fry"))
      return "/images/fish-fry.png"
    if (name.includes("crab masala"))
      return "/images/crab-masala.png"
    if (name.includes("prawn curry"))
      return "/images/prawn-curry.png"

    return null
  }

  // Dish card reused for menu and wishlist
  const renderDishCard = (dish) => {
    const imageUrl =
      dish.image_url || dish.image || dish.imageUrl || getDishImage(dish)

    return (
      <div className="menu-card" key={dish.id}>
        <div className="dish-image">
          {imageUrl ? (
            <img
              src={imageUrl}
              alt={dish.name}
              onError={(event) => {
                event.currentTarget.style.display = 'none'
                event.currentTarget.parentElement.textContent = '🍽️'
              }}
            />
          ) : (
            <span>🍽️</span>
          )}
        </div>

        <button
          className={`wishlist-button ${isWishlisted(dish.id) ? 'wishlisted' : ''}`}
          onClick={() => toggleWishlist(dish)}
          title="Add to wishlist"
          aria-label="Toggle wishlist"
        >
          {isWishlisted(dish.id) ? '♥' : '♡'}
        </button>

        <div className="dish-details">
          <h3>{dish.name}</h3>
          <p>Dish ID: {dish.id}</p>
          <strong>₹{dish.price}</strong>

          <button
            className="add-cart-button"
            onClick={() => addDishToCart(dish)}
            disabled={cartLoading}
          >
            {cartLoading ? 'Please wait...' : 'Add to Cart 🛒'}
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="app">

      {/* Navigation */}
      <header className="navbar">
        <h1>🍔 Twiggy Genie</h1>
        <span className="tagline">Your AI Food Ordering Assistant</span>

        <div className="nav-actions">
      
          <button onClick={() => {
        setShowProfile(true)
        setShowCart(false)
        setShowWishlist(false)
        setSelectedRestaurant(null)
      }}>
        👤 Profile
      </button>
          <button onClick={() => {
            setShowWishlist(true)
            setShowCart(false)
            setSelectedRestaurant(null)
          }}>
            ♥ Wishlist ({wishlist.length})
          </button>

          <button onClick={() => loadCart()} disabled={cartLoading}>
            🛒 My Cart
          </button>
        </div>
      </header>

      <main className="main-content">

        {/* Welcome */}
        <section className="welcome">
          <h2>Hungry? Let Genie help! ✨</h2>
          <p>Discover restaurants, explore menus and order your favourite food.</p>
        </section>

        {/* Restaurant list */}
        {!selectedRestaurant && !showCart && !showWishlist && !showProfile && (
          <section className="restaurant-section">
            <h2>Discover Restaurants</h2>
            <p className="section-description">
              Explore restaurants available in our food network.
              Select a restaurant to discover its menu.
            </p>

            {loading && <p>Loading restaurants...</p>}
            {error && <p>{error}</p>}

            {!loading && !error && (
              <div className="restaurant-grid">
                {restaurants.map(restaurant => (
                  <div
                    className="restaurant-card"
                    key={restaurant.id}
                    onClick={() => handleRestaurantClick(restaurant)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={event => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault()
                        handleRestaurantClick(restaurant)
                      }
                    }}
                  >
                    <div className="food-image">🍽️</div>
                    <h3>{restaurant.name}</h3>
                    <p>{restaurant.cuisine || 'Delicious food'}</p>
                    <p>{restaurant.city}</p>
                    <span>Explore Menu →</span>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* Restaurant menu */}
        {selectedRestaurant && !showCart && !showWishlist && !showProfile && (
          <section className="menu-section">
            <button className="back-button" onClick={handleBack}>
              ← Back to Restaurants
            </button>

            <div className="menu-heading">
              <h2>{selectedRestaurant.name}</h2>
              <p>{selectedRestaurant.cuisine} · {selectedRestaurant.city}</p>
              <p>Restaurant ID: {selectedRestaurant.id}</p>
            </div>

            <h3 className="menu-title">🍴 Explore Our Menu</h3>

            {menuLoading && <p>Loading menu...</p>}
            {menuError && <p>{menuError}</p>}
            {cartError && <p>{cartError}</p>}

            {!menuLoading && !menuError && (
              <div className="menu-grid">
                {menu.map(dish => renderDishCard(dish))}
              </div>
            )}
          </section>
        )}

        {/* Wishlist */}
        {showWishlist && (
          <section className="wishlist-section">
            <button className="back-button" onClick={handleBack}>
              ← Continue Shopping
            </button>

            <h2>♥ Your Wishlist</h2>
            <p className="section-description">
              Your favourite dishes, saved in one place.
            </p>

            {wishlist.length === 0 ? (
              <p>Your wishlist is empty. Explore menus and save dishes you love!</p>
            ) : (
              <div className="menu-grid">
                {wishlist.map(dish => renderDishCard(dish))}
              </div>
            )}
          </section>
        )}

        {/* Shopping cart */}
        {showCart && (
          <section className="cart-section">
            <button
              className="back-button"
              onClick={() => {
                setShowCart(false)
                setOrderPreview(null)
                setOrderResult(null)
              }}
            >
              ← Continue Shopping
            </button>

            <h2>🛒 Your Shopping Cart</h2>

            {cartLoading && <p>Loading cart...</p>}
            {cartError && <p>{cartError}</p>}

            {cart && !orderResult && (
              <>
                {cart.items && cart.items.length > 0 ? (
                  <>
                    <div className="cart-table-wrapper">
                      <table className="cart-table">
                        <thead>
                          <tr>
                            <th>Dish ID</th>
                            <th>Dish Name</th>
                            <th>Quantity</th>
                            <th>Cash</th>
                          </tr>
                        </thead>

                        <tbody>
                          {cart.items.map((item, index) => (
                            <tr key={item.id || index}>
                              <td>{item.dish_id}</td>
                              <td>{item.dish_name}</td>
                              <td>{item.quantity}</td>
                              <td>₹{item.price * item.quantity}</td>
                            </tr>
                          ))}
                        </tbody>

                        <tfoot>
                          <tr>
                            <td colSpan="3"><strong>Total Cash</strong></td>
                            <td><strong>₹{cart.total}</strong></td>
                          </tr>
                        </tfoot>
                      </table>
                    </div>

                    {!orderPreview && (
                      <button
                        className="checkout-button"
                        onClick={handleCheckout}
                        disabled={orderLoading || cartLoading}
                      >
                        {orderLoading ? 'Preparing Order...' : 'Proceed to Checkout'}
                      </button>
                    )}
                  </>
                ) : (
                  <p>Your cart is empty. Explore menus and add some food!</p>
                )}
              </>
            )}

            {orderError && <p className="error-message">{orderError}</p>}

            {orderPreview && (
              <div className="order-preview">
                <h2>📋 Order Preview</h2>
                <p>Order ID: {orderPreview.order_id}</p>
                <p>Status: {orderPreview.status}</p>
                <h3>Total: ₹{orderPreview.total_amount}</h3>
                <p>
                  Confirmation ID: <strong>{orderPreview.confirmation_id}</strong>
                </p>
                <p>
                  Please check your order details. Your order has NOT been placed yet.
                </p>

                {Number(orderPreview.total_amount) > 2000 && (
  <p className="error-message">
    ⚠️ Your order exceeds ₹2,000.
    {largeOrderStep
      ? ' Please confirm once more to place this order.'
      : ' An additional confirmation is required.'}
  </p>
)}

<button
  onClick={handlePlaceOrder}
  disabled={orderLoading}
>
  {orderLoading
    ? 'Placing Order...'
    : Number(orderPreview.total_amount) > 2000 && largeOrderStep
      ? 'Confirm Large Order & Place'
      : 'Confirm & Place Order'}
</button>

              <button
  onClick={() => {
    setOrderPreview(null)
    setLargeOrderStep(false)
  }}
  disabled={orderLoading}
>
  Cancel Preview
</button>
              </div>
            )}

            {orderResult && (
              <div className="order-success">
                <h2>🎉 Order Placed Successfully!</h2>
                <p>Order ID: {orderResult.order_id}</p>
                <p>Confirmation ID: {orderResult.confirmation_id || 'Confirmed'}</p>
                <p>Status: {orderResult.status || 'PLACED'}</p>
                <p>Total: ₹{orderResult.total_amount ?? orderResult.total}</p>
                <p>Thank you for ordering with Twiggy Genie!</p>
              </div>
            )}
          </section>
        )}

        {/* Profile form */}
        {showProfile && (
          <section className="profile-section">
            <h2>👤 Create Your Food Profile</h2>
            <p>Tell Genie your food preferences before adding dishes to your cart.</p>

            <form onSubmit={createProfile}>
              <label>Diet Preference</label>
              <select value={diet} onChange={event => setDiet(event.target.value)}>
                <option value="veg">Vegetarian</option>
                <option value="jain">Jain</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="nonveg">Non-Vegetarian</option>
              </select>

              <label>Allergens (comma separated)</label>
              <input
                value={allergens}
                onChange={event => setAllergens(event.target.value)}
                placeholder="Example: peanuts, dairy"
              />

              <label>Your City</label>
              <select value={city} onChange={event => setCity(event.target.value)}>
                <option value="Bengaluru">Bengaluru</option>
                <option value="Mumbai">Mumbai</option>
                <option value="Delhi">Delhi</option>
                <option value="Hyderabad">Hyderabad</option>
                <option value="Pune">Pune</option>
                <option value="Chennai">Chennai</option>
              </select>

              <label>Food Budget (₹)</label>
              <input
                type="number"
                min="1"
                value={budget}
                onChange={event => setBudget(event.target.value)}
                required
              />

              {profileError && <p className="error-message">{profileError}</p>}

              <button type="submit" disabled={profileLoading}>
                {profileLoading ? 'Creating Profile...' : 'Create Profile & Continue'}
              </button>

              <button
                type="button"
                onClick={() => {
                  setShowProfile(false)
                  setPendingDish(null)
                }}
              >
                Cancel
              </button>
            </form>
          </section>
        )}

        {/* Working Genie chat */}
        {!showProfile && (
  <section className="chat-section">
          <h2>💬 Chat with Genie</h2>
          <p>Ask Genie to discover restaurants, explore menus and manage your food choices.</p>

          <div className="chat-messages">
            {chatMessages.map((message, index) => (
              <div
                className={`chat-message ${message.role === 'user' ? 'user-message' : 'genie-message'}`}
                key={index}
              >
                <strong>
                  {message.role === 'user' ? 'You' : '✨ Genie'}
                </strong>

                <p style={{ whiteSpace: 'pre-wrap' }}>
                  {message.content}
                </p>

                {message.toolTrace?.length > 0 && (
  <details className="tool-trace">
    <summary>
      🔧 How Genie found these results ({message.toolTrace.length} tools)
    </summary>

    {message.toolTrace.map((tool, toolIndex) => (
      <div key={toolIndex}>
        <strong>{tool.tool}</strong>
        <pre>
          {JSON.stringify(tool.arguments || {}, null, 2)}
        </pre>
      </div>
    ))}
  </details>
)}
              </div>
            ))}

            {chatLoading && (
              <div className="chat-message genie-message">
                <strong>✨ Genie</strong>
                <p>Thinking... 🍽️</p>
              </div>
            )}
          </div>

          {chatError && (
            <p className="error-message">{chatError}</p>
          )}

          <form className="chat-input" onSubmit={sendChatMessage}>
            <input
              type="text"
              value={chatInput}
              onChange={event => setChatInput(event.target.value)}
              placeholder="Ask Genie what you would like to eat..."
              disabled={chatLoading}
            />

            <button
              type="submit"
              disabled={chatLoading || !chatInput.trim()}
            >
              {chatLoading ? 'Thinking...' : 'Send'}
            </button>
          </form>

          {!token && (
            <p className="chat-hint">
              Create your food profile to start chatting with Genie.
            </p>
          )}
        </section>
)}
      </main>

      <footer>
        <p>© 2026 Twiggy Genie | Powered by AI</p>
      </footer>
    </div>
  )
}

export default App