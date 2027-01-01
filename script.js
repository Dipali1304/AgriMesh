
document.addEventListener("DOMContentLoaded", function () {

    // =================================
    // CURRENT LOCATION MAP
    // =================================

    const mapElement = document.getElementById("farmerMap");

    if (mapElement) {

        const locationName =
            document.getElementById("locationName");

        const coordinates =
            document.getElementById("coordinates");

        if (!navigator.geolocation) {

            locationName.textContent = "Location not supported";
            coordinates.textContent = "Use a supported browser.";

            return;
        }

        locationName.textContent = "Fetching your location...";
        coordinates.textContent = "Please allow GPS permission.";

        navigator.geolocation.getCurrentPosition(

            function (position) {

                const latitude = position.coords.latitude;
                const longitude = position.coords.longitude;

                // CREATE MAP

                const map = L.map("farmerMap").setView(
                    [latitude, longitude], 15
                );

                // ESRI FREE PUBLIC MAP TILES
                // NO API KEY REQUIRED FOR BASIC VIEWING

                L.tileLayer(
                    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
                    {
                        attribution:
                        "Tiles &copy; Esri &mdash; Sources: Esri, HERE, Garmin, OpenStreetMap contributors",
                        maxZoom: 19
                    }
                ).addTo(map);

                // LOCATION MARKER

                L.marker([latitude, longitude])
                    .addTo(map)
                    .bindPopup("Your Current Location")
                    .openPopup();

                // LOCATION CIRCLE

                L.circle([latitude, longitude], {
                    radius: 100,
                    color: "#47734a",
                    fillColor: "#9acb65",
                    fillOpacity: 0.15
                }).addTo(map);

                // DISPLAY COORDINATES

                coordinates.textContent =
                    "Latitude: " + latitude.toFixed(5) +
                    " | Longitude: " + longitude.toFixed(5);

                locationName.textContent =
                    "Current location detected";

                setTimeout(function () {
                    map.invalidateSize();
                }, 500);

                // GET READABLE ADDRESS

                fetch(
                    "https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat="
                    + encodeURIComponent(latitude)
                    + "&lon="
                    + encodeURIComponent(longitude)
                )

                .then(response => {

                    if (!response.ok) {
                        throw new Error("Address unavailable");
                    }

                    return response.json();

                })

                .then(data => {

                    if (data.display_name) {
                        locationName.textContent =
                            data.display_name;
                    }

                })

                .catch(error => {

                    console.log("Address error:", error);

                    locationName.textContent =
                        "Current location detected";

                });

            },

            function (error) {

                locationName.textContent =
                    "Unable to fetch location";

                if (error.code === 1) {

                    coordinates.textContent =
                        "Please allow location permission.";

                } else {

                    coordinates.textContent =
                        "Check your GPS and try again.";

                }

            },

            {
                enableHighAccuracy: true,
                timeout: 20000,
                maximumAge: 60000
            }

        );

    }


    // =================================
    // REGISTRATION VALIDATION
    // =================================

    const registerForm =
        document.getElementById("registerForm");

    if (registerForm) {

        registerForm.addEventListener("submit", function (event) {

            event.preventDefault();

            const password =
                document.getElementById("registerPassword").value;

            const confirmPassword =
                document.getElementById("confirmPassword").value;

            const message =
                document.getElementById("registerMessage");

            if (password !== confirmPassword) {

                message.style.color = "red";
                message.textContent = "Passwords do not match.";

                return;
            }

            message.style.color = "#47734a";

            message.textContent =
                "Form validated successfully! Backend is not connected yet.";

        });

    }


    // =================================
    // LOGIN VALIDATION
    // =================================

    const loginForm =
        document.getElementById("loginForm");

    if (loginForm) {

        loginForm.addEventListener("submit", function (event) {

            event.preventDefault();

            const message =
                document.getElementById("loginMessage");

            message.style.color = "#47734a";

            message.textContent =
                "Backend authentication is not connected yet.";

        });

    }

});
