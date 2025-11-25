document.addEventListener('DOMContentLoaded', () => {
    const chatForm = document.getElementById('chatForm');
    const userInput = document.getElementById('userInput');
    const chatContainer = document.getElementById('chatContainer');
    const suggestionsContainer = document.getElementById('suggestions');
    const clearChatBtn = document.getElementById('clearChat');
    
    // Track conversation state
    let conversationId = null;
    let isProcessing = false;

    // Initialize the chat
    initChat();

    // Event Listeners
    chatForm.addEventListener('submit', handleFormSubmit);
    clearChatBtn.addEventListener('click', resetChat);
    userInput.addEventListener('keydown', handleKeyDown);

    // Handle form submission
    async function handleFormSubmit(e) {
        e.preventDefault();
        const message = userInput.value.trim();
        
        if (!message || isProcessing) return;
        
        // Add user message to chat
        addMessage('user', message);
        userInput.value = '';
        
        // Show typing indicator
        const typingIndicatorId = showTypingIndicator();
        
        try {
            isProcessing = true;
            
            // Send message to backend
            const response = await fetch('/api/v1/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message,
                    conversation_id: conversationId
                })
            });
            
            if (!response.ok) {
                throw new Error('Failed to get response from server');
            }
            
            const data = await response.json();
            
            // Update conversation ID if this is a new conversation
            if (!conversationId) {
                conversationId = data.conversation_id;
                // Save conversation ID to localStorage
                localStorage.setItem('shoppingAssistantConversationId', conversationId);
            }
            
            // Remove typing indicator
            removeTypingIndicator(typingIndicatorId);
            
            // Add assistant's response
            addMessage('assistant', data.response, data.metadata);
            
            // Show suggestions if any
            showSuggestions(data.suggestions || []);
            
        } catch (error) {
            console.error('Error:', error);
            removeTypingIndicator(typingIndicatorId);
            addMessage('assistant', 'Sorry, I encountered an error. Please try again.');
        } finally {
            isProcessing = false;
            scrollToBottom();
        }
    }

    // Add a message to the chat
    function addMessage(role, content, metadata = null) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${role}-message`;
        
        const messageContent = document.createElement('div');
        messageContent.className = 'message-content p-4 rounded-lg shadow max-w-3xl mx-auto';
        
        // Add different styling based on role
        if (role === 'user') {
            messageContent.classList.add('bg-blue-600', 'text-white', 'ml-auto', 'mr-0');
        } else {
            messageContent.classList.add('bg-gray-100', 'text-gray-800', 'mr-auto', 'ml-0');
        }
        
        // Handle different content types
        if (typeof content === 'string') {
            // Simple text message
            messageContent.innerHTML = content.replace(/\n/g, '<br>');
            
            // Add metadata if it's a product recommendation
            if (metadata && metadata.products) {
                messageContent.innerHTML += createProductCards(metadata.products);
            }
        } else if (typeof content === 'object') {
            // Handle structured content
            messageContent.innerHTML = formatStructuredContent(content);
        }
        
        messageDiv.appendChild(messageContent);
        chatContainer.appendChild(messageDiv);
        scrollToBottom();
    }
    
    // Create product cards from product data
    function createProductCards(products) {
        if (!Array.isArray(products) || products.length === 0) return '';
        
        return `
            <div class="mt-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                ${products.map(product => `
                    <div class="product-card bg-white rounded-lg shadow-md overflow-hidden border border-gray-200">
                        ${product.image_url ? `
                            <img src="${product.image_url}" alt="${product.title}" class="w-full h-48 object-cover">
                        ` : ''}
                        <div class="p-4">
                            <h3 class="font-semibold text-lg mb-2">${product.title}</h3>
                            <p class="text-green-600 font-bold text-xl mb-2">${product.currency || '₹'}${product.price.toFixed(2)}</p>
                            ${product.rating ? `
                                <div class="flex items-center mb-2">
                                    ${generateStarRating(product.rating)}
                                    <span class="text-sm text-gray-600 ml-2">(${product.review_count || 0} reviews)</span>
                                </div>
                            ` : ''}
                            <a href="${product.url}" target="_blank" class="text-blue-600 hover:underline text-sm">
                                View on ${product.platform || 'store'}
                            </a>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
    }
    
    // Generate star rating HTML
    function generateStarRating(rating) {
        const fullStars = Math.floor(rating);
        const hasHalfStar = rating % 1 >= 0.5;
        let stars = '';
        
        // Add full stars
        for (let i = 0; i < fullStars; i++) {
            stars += '<i class="fas fa-star text-yellow-400"></i>';
        }
        
        // Add half star if needed
        if (hasHalfStar) {
            stars += '<i class="fas fa-star-half-alt text-yellow-400"></i>';
        }
        
        // Add empty stars
        const emptyStars = 5 - Math.ceil(rating);
        for (let i = 0; i < emptyStars; i++) {
            stars += '<i class="far fa-star text-yellow-400"></i>';
        }
        
        return stars;
    }
    
    // Format structured content
    function formatStructuredContent(content) {
        // Handle different types of structured content
        if (content.type === 'comparison') {
            return formatComparisonContent(content);
        } else if (content.type === 'product_list') {
            return createProductCards(content.products);
        }
        
        // Default: convert to string
        return JSON.stringify(content, null, 2);
    }
    
    // Format comparison content
    function formatComparisonContent(comparison) {
        if (!comparison.products || !Array.isArray(comparison.products)) {
            return 'No products to compare.';
        }
        
        // Create a comparison table
        let html = `
            <div class="overflow-x-auto mt-4">
                <table class="min-w-full bg-white rounded-lg overflow-hidden">
                    <thead class="bg-gray-100">
                        <tr>
                            <th class="py-2 px-4 text-left">Product</th>
                            <th class="py-2 px-4 text-left">Price</th>
                            <th class="py-2 px-4 text-left">Rating</th>
                            <th class="py-2 px-4 text-left">Platform</th>
                        </tr>
                    </thead>
                    <tbody>
        `;
        
        comparison.products.forEach(product => {
            html += `
                <tr class="border-t border-gray-200 hover:bg-gray-50">
                    <td class="py-2 px-4">
                        <a href="${product.url}" target="_blank" class="text-blue-600 hover:underline">
                            ${product.title}
                        </a>
                    </td>
                    <td class="py-2 px-4">${product.currency || '₹'}${product.price.toFixed(2)}</td>
                    <td class="py-2 px-4">
                        <div class="flex items-center">
                            ${generateStarRating(product.rating || 0)}
                            <span class="ml-1 text-sm text-gray-600">(${product.review_count || 0})</span>
                        </div>
                    </td>
                    <td class="py-2 px-4">${product.platform || 'N/A'}</td>
                </tr>
            `;
        });
        
        html += `
                    </tbody>
                </table>
            </div>
        `;
        
        return html;
    }
    
    // Show typing indicator
    function showTypingIndicator() {
        const typingId = 'typing-' + Date.now();
        const typingDiv = document.createElement('div');
        typingDiv.id = typingId;
        typingDiv.className = 'chat-message bot-message';
        
        const typingContent = document.createElement('div');
        typingContent.className = 'typing-indicator bg-gray-100 p-4 rounded-lg shadow max-w-3xl mx-auto';
        
        typingContent.innerHTML = `
            <div class="flex items-center">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <span class="ml-2 text-gray-600">Shopping Assistant is typing...</span>
            </div>
        `;
        
        typingDiv.appendChild(typingContent);
        chatContainer.appendChild(typingDiv);
        scrollToBottom();
        
        return typingId;
    }
    
    // Remove typing indicator
    function removeTypingIndicator(id) {
        const indicator = document.getElementById(id);
        if (indicator) {
            indicator.remove();
        }
    }
    
    // Show suggestion buttons
    function showSuggestions(suggestions) {
        if (!Array.isArray(suggestions) || suggestions.length === 0) {
            suggestionsContainer.innerHTML = '';
            return;
        }
        
        suggestionsContainer.innerHTML = '';
        
        suggestions.forEach(suggestion => {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'suggestion-btn text-sm';
            button.textContent = suggestion;
            button.addEventListener('click', () => {
                userInput.value = suggestion;
                chatForm.dispatchEvent(new Event('submit'));
            });
            suggestionsContainer.appendChild(button);
        });
    }
    
    // Initialize chat
    function initChat() {
        // Load conversation ID from localStorage if it exists
        conversationId = localStorage.getItem('shoppingAssistantConversationId');
        
        // Clear the chat container except for the welcome message
        const welcomeMessage = chatContainer.querySelector('.chat-message');
        chatContainer.innerHTML = '';
        if (welcomeMessage) {
            chatContainer.appendChild(welcomeMessage);
        }
        
        // If we have a conversation ID, try to load the history
        if (conversationId) {
            loadChatHistory();
        }
    }
    
    // Load chat history
    async function loadChatHistory() {
        try {
            const response = await fetch(`/api/v1/chat/history/${conversationId}`);
            if (response.ok) {
                const messages = await response.json();
                
                // Clear the chat container
                chatContainer.innerHTML = '';
                
                // Add each message to the chat
                messages.forEach(msg => {
                    addMessage(msg.role, msg.content, msg.metadata || null);
                });
                
                scrollToBottom();
            }
        } catch (error) {
            console.error('Error loading chat history:', error);
        }
    }
    
    // Reset chat
    function resetChat() {
        if (confirm('Are you sure you want to clear the chat history?')) {
            // Clear conversation ID
            conversationId = null;
            localStorage.removeItem('shoppingAssistantConversationId');
            
            // Reset the chat UI
            initChat();
            
            // Clear any suggestions
            suggestionsContainer.innerHTML = '';
        }
    }
    
    // Handle keyboard shortcuts
    function handleKeyDown(e) {
        // Submit form on Enter (but allow Shift+Enter for new lines)
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatForm.dispatchEvent(new Event('submit'));
        }
    }
    
    // Scroll chat to bottom
    function scrollToBottom() {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
    
    // Auto-resize textarea
    function autoResizeTextarea() {
        userInput.style.height = 'auto';
        userInput.style.height = (userInput.scrollHeight) + 'px';
    }
    
    // Initialize auto-resize for the textarea
    userInput.addEventListener('input', autoResizeTextarea);
    
    // Initial resize
    autoResizeTextarea();
});
