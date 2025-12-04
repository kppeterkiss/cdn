document.addEventListener('DOMContentLoaded', () => {
    const servicesContainer = document.getElementById('services-container');

    /**
     * Fetches service data from the backend and renders it.
     */
    async function fetchServices() {
        try {
            const response = await fetch('/api/services');
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const services = await response.json();
            renderServices(services);
        } catch (error) {
            console.error("Failed to fetch services:", error);
            servicesContainer.innerHTML = '<p style="color: red;">Could not load services. Is the backend running?</p>';
        }
    }

    /**
     * Renders the list of services into the DOM.
     * @param {Array} services - An array of service objects.
     */// ... existing code ...
        function renderServices(services) {
            // Clear previous content
            servicesContainer.innerHTML = '';

            if (!services || services.length === 0) {
                servicesContainer.innerHTML = '<p>No active services found.</p>';
                return;
            }

            // Group services by pop_id
            const groupedServices = {};
            services.forEach(service => {
                const popId = service.pop_id || 'Other';
                if (!groupedServices[popId]) {
                    groupedServices[popId] = [];
                }
                groupedServices[popId].push(service);
            });

            // Render each group
            Object.keys(groupedServices).sort().forEach(popId => {
                const groupWrapper = document.createElement('div');
                groupWrapper.className = 'pop-group';
                groupWrapper.style.marginBottom = '20px';
                groupWrapper.innerHTML = `<h3>POP ID: ${popId}</h3>`;

                const groupContainer = document.createElement('div');
                groupContainer.style.display = 'flex';
                groupContainer.style.flexWrap = 'wrap';
                groupContainer.style.gap = '10px';

                groupedServices[popId].forEach(service => {
                    // Create the main card element
                    const card = document.createElement('div');
                    card.className = 'service-card';

                    // Apply background color based on Active attribute
                    // Active is 1 -> light green, 0 -> light red
                    const isActive = service.Active == 1;
                    const statusClass = isActive ? 'status-green' : 'status-red';
                    card.classList.add(statusClass);

                    // Build the card's inner HTML
                    let attributesHTML = '';
                    // Loop over all properties of the service object
                    for (const [key, value] of Object.entries(service)) {
                        // Bold the Host attribute as requested
                        if (key.toLowerCase() === 'host') {
                            attributesHTML += `<p><strong>${key}:</strong> <strong>${value}</strong></p>`;
                        } else {
                            attributesHTML += `<p><strong>${key}:</strong> ${value}</p>`;
                        }
                    }

                    card.innerHTML = `
                        <h3>${service.name || service.Host || 'Unknown Service'}</h3>
                        <div class="attributes">
                            ${attributesHTML}
                        </div>
                        <div class="actions">
                            <button class="btn-activate" onclick="setStatus('${service.Host}', 1)">
                                Activate (Status: 1)
                            </button>
                            <button class="btn-deactivate" onclick="setStatus('${service.Host}', 0)">
                                Deactivate (Status: 0)
                            </button>
                        </div>
                    `;

                    groupContainer.appendChild(card);
                });

                groupWrapper.appendChild(groupContainer);
                servicesContainer.appendChild(groupWrapper);
            });
        }

    /**
     * Sends a request to the backend to change a service's status.
     * This function is attached to the window object to be callable from onclick.
     * @param {string} host - The host of the service (e.g., "service-a:8000").
     * @param {number} status - The new status (1 or 0).
     */
    window.setStatus = async (host, status) => {
        if (!host) {
            alert('Error: Service host is unknown.');
            return;
        }

        try {
            const response = await fetch(`/api/set_status?host=${host}&status=${status}`);
            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || 'Failed to set status');
            }

            console.log('Status set successfully:', result);
            // Refresh the service list immediately after action
            fetchServices();

        } catch (error) {
            console.error('Error setting status:', error);
            alert(`Failed to set status for ${host}: ${error.message}`);
        }
    };

    // --- Initial Load and Polling ---

    // Fetch data immediately on load
    fetchServices();

    // Set up polling to refresh data every 5 seconds (5000 ms)
    setInterval(fetchServices, 5000);
});
