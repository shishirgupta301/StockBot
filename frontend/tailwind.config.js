/** @type {import('tailwindcss').Config} */
// Step 10: Tailwind CSS configuration
module.exports = {
  content: [
    "./src/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Stock market color scheme
        gain: "#22c55e",    // Green for gains
        loss: "#ef4444",    // Red for losses
        hold: "#f59e0b",    // Amber for hold
        primary: "#3b82f6", // Blue for primary actions
      },
    },
  },
  plugins: [],
};
