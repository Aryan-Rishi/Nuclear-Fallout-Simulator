radial velocity and vertical velocity is merely a hardcoded value 


The short answer is: **These specific coefficients (50.0, 30.0) and exponents (0.15, 0.12) do not come from a single standard textbook source like Glasstone & Dolan.** They appear to be "developer-tuned" approximations—values chosen because they produce plausible simulation results (velocities of 50–200 m/s) rather than being strict physics derivations.

However, I can point you to the **standard source** for where the *logic* comes from, which you can use to replace them if you want higher fidelity.

### The Standard Source: Glasstone & Dolan (1977)
The "Bible" of nuclear effects is *The Effects of Nuclear Weapons* by Samuel Glasstone and Philip J. Dolan.

*   **Cloud Height ($H$)**: $H \approx 3000 \cdot Y^{0.25}$ (roughly). Your code uses $Y^{0.2}$, which is close.
*   **Cloud Radius ($R$)**: $R \approx Y^{0.4}$ (roughly).
*   **Rise Time ($t$)**: The time it takes to stabilize scales approximately as $Y^{0.25}$ to $Y^{0.3}$.

### How to Derive "Real" Coefficients
Since Velocity = Distance / Time, we can derive the scaling laws from Glasstone's data:

1.  **Vertical Velocity ($v_z$)**:
    $$ v_z \approx \frac{H}{t} \propto \frac{Y^{0.25}}{Y^{0.25}} \approx \text{Constant} $$
    *   *Reality Check*: This implies large clouds don't rise *that* much faster than small ones, they just rise *longer*.
    *   *Your Code*: Uses $Y^{0.12}$, which is a weak dependence, respecting this physics.

2.  **Radial Velocity ($v_r$)**:
    $$ v_r \approx \frac{R}{t} \propto \frac{Y^{0.4}}{Y^{0.25}} \approx Y^{0.15} $$
    *   *Reality Check*: This matches your code's exponent ($0.15$) almost exactly! The math holds up.

### Conclusion
*   **Exponents ($0.15, 0.12$)**: These are mathematically sound derivatives of the radius/time scaling laws found in Glasstone (Chapter 2 & 9).
*   **Coefficients ($50.0, 30.0$)**: These are likely "tuned" constants to make the units work out (converting arbitrary proportionalities into meters/second). There is no specific page in a textbook that mandates "50.0".

**If you need a citation for your project:**
Cite *Glasstone, S., & Dolan, P. J. (1977). The Effects of Nuclear Weapons*, focusing on the cloud dimensions and rise time scaling in **Chapter 2 (Start)** and **Chapter 9 (Residual Radiation)**. State that velocities are derived as first-order approximations ($d/t$) from these scaling laws.

