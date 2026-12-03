"""Validated MCU pin maps (checked against the KiCad H563 symbol alternates and ST DS15137 for the C5A3)."""

# (net, pin name, peripheral function)
H5 = [
    ("ETH_REF_CLK", "PA1", "ETH_REF_CLK"), ("ETH_MDIO", "PA2", "ETH_MDIO"), ("ETH_MDC", "PC1", "ETH_MDC"),
    ("ETH_CRS_DV", "PA7", "ETH_CRS_DV"), ("ETH_RXD0", "PC4", "ETH_RXD0"), ("ETH_RXD1", "PC5", "ETH_RXD1"),
    ("ETH_TX_EN", "PA5", "ETH_TX_EN"), ("ETH_TXD0", "PB12", "ETH_TXD0"), ("ETH_TXD1", "PB15", "ETH_TXD1"),
    ("QSPI_CLK", "PB2", "OCTOSPI1_CLK"), ("QSPI_NCS", "PB10", "OCTOSPI1_NCS"), ("QSPI_IO0", "PD11", "OCTOSPI1_IO0"),
    ("QSPI_IO1", "PD12", "OCTOSPI1_IO1"), ("QSPI_IO2", "PE2", "OCTOSPI1_IO2"), ("QSPI_IO3", "PD13", "OCTOSPI1_IO3"),
    ("USB_DM", "PA11", "USB_DM"), ("USB_DP", "PA12", "USB_DP"),
    ("IF_4G_TXD", "PD5", "USART2_TX"), ("IF_4G_RXD", "PD6", "USART2_RX"), ("IF_4G_RTS", "PD4", "USART2_RTS"),
    ("IF_4G_CTS", "PD3", "USART2_CTS"), ("IF_SB_TX", "PD8", "USART3_TX"), ("IF_SB_RX", "PD9", "USART3_RX"),
    ("IF_SB_DE", "PB14", "USART3_DE"), ("IF_RS485_TX", "PC12", "UART5_TX"), ("IF_RS485_RX", "PD2", "UART5_RX"),
    ("IF_RS485_DE", "PC8", "UART5_DE"), ("IF_CAN_TX", "PD1", "FDCAN1_TX"), ("IF_CAN_RX", "PD0", "FDCAN1_RX"),
    ("IF_I2C_SCL", "PB8", "I2C1_SCL"), ("IF_I2C_SDA", "PB9", "I2C1_SDA"),
    ("IF_HS_IN1", "PE9", "TIM1_CH1"), ("IF_HS_IN2", "PE11", "TIM1_CH2"), ("IF_HS_IN3", "PE13", "TIM1_CH3"),
    ("IF_HS_IN4", "PE14", "TIM1_CH4"), ("IF_XO1", "PC6", "TIM3_CH1"), ("IF_XO2", "PC7", "TIM3_CH2"),
    ("IF_DI1", "PB6", "TIM4_CH1"), ("IF_DI2", "PB7", "TIM4_CH2"), ("IF_DI3", "PE3", "GPIO"), ("IF_DI4", "PE4", "GPIO"),
    ("IF_DI5", "PE5", "GPIO"), ("IF_DI6", "PE6", "GPIO"),
    ("IF_AI1", "PA0", "ADC1_INP0"), ("IF_AI2", "PA3", "ADC1_INP15"), ("IF_AI3", "PA4", "ADC1_INP18"),
    ("IF_AI4", "PA6", "ADC1_INP3"), ("IF_HS_IS", "PB0", "ADC1_INP9"), ("IF_VIN_MON", "PB1", "ADC1_INP5"),
    ("IF_SPARE1", "PC0", "ADC1_INP10"), ("CARD_ID_TYPE", "PC2", "ADC1_INP12"), ("CARD_ID_REV", "PC3", "ADC1_INP13"),
    ("IF_OUT_EN", "PE10", "GPIO"), ("IF_SPARE4", "PE12", "GPIO"), ("IF_SPARE5", "PD7", "GPIO"), ("IF_I2C_INT_N", "PE15", "EXTI15"),
    ("IF_SPARE2", "PD10", "GPIO"), ("IF_SPARE3", "PD14", "GPIO"), ("LED_RUN", "PD15", "GPIO"), ("PHY_NRST", "PE0", "GPIO"),
]
C5 = [
    ("QSPI_CLK", "PB2", "XSPI1_CLK"), ("QSPI_NCS", "PB10", "XSPI1_NCS1"), ("QSPI_IO0", "PD11", "XSPI1_IO0"),
    ("QSPI_IO1", "PD12", "XSPI1_IO1"), ("QSPI_IO2", "PE2", "XSPI1_IO2"), ("QSPI_IO3", "PD13", "XSPI1_IO3"),
    ("USB_DM", "PA11", "USB_DM"), ("USB_DP", "PA12", "USB_DP"),
    ("IF_4G_TXD", "PD5", "USART2_TX"), ("IF_4G_RXD", "PD6", "USART2_RX"), ("IF_4G_RTS", "PD4", "USART2_RTS"),
    ("IF_4G_CTS", "PD3", "USART2_CTS"), ("IF_SB_TX", "PD8", "USART3_TX"), ("IF_SB_RX", "PD9", "USART3_RX"),
    ("IF_SB_DE", "PB14", "USART3_RTS/DE"), ("IF_RS485_TX", "PC12", "UART5_TX"), ("IF_RS485_RX", "PD2", "UART5_RX"),
    ("IF_RS485_DE", "PC8", "UART5_RTS/DE"), ("IF_CAN_TX", "PD1", "FDCAN1_TX"), ("IF_CAN_RX", "PD0", "FDCAN1_RX"),
    ("IF_I2C_SCL", "PB8", "I2C1_SCL"), ("IF_I2C_SDA", "PB9", "I2C1_SDA"),
    ("IF_HS_IN1", "PE9", "TIM1_CH1"), ("IF_HS_IN2", "PE11", "TIM1_CH2"), ("IF_HS_IN3", "PE13", "TIM1_CH3"),
    ("IF_HS_IN4", "PE14", "TIM1_CH4"), ("IF_XO1", "PC6", "TIM3_CH1"), ("IF_XO2", "PC7", "TIM3_CH2"),
    ("IF_DI1", "PB6", "TIM4_CH1"), ("IF_DI2", "PB7", "TIM4_CH2"), ("IF_DI3", "PE3", "GPIO"), ("IF_DI4", "PE4", "GPIO"),
    ("IF_DI5", "PE5", "GPIO"), ("IF_DI6", "PE6", "GPIO"),
    ("IF_AI1", "PA4", "ADC1_IN4"), ("IF_AI2", "PA5", "ADC1_IN5"), ("IF_AI3", "PA6", "ADC1_IN6"), ("IF_AI4", "PA7", "ADC1_IN7"),
    ("IF_HS_IS", "PC0", "ADC1_IN8"), ("IF_VIN_MON", "PC4", "ADC2_IN4"), ("IF_SPARE1", "PC5", "ADC2_IN5"),
    ("AI5_ADC", "PE7", "ADC3_IN3"), ("AI6_ADC", "PE8", "ADC3_IN4"), ("CARD_ID_TYPE", "PE12", "ADC3_IN8"),
    ("CARD_ID_REV", "PE15", "ADC3_IN11"), ("IF_OUT_EN", "PE10", "GPIO"), ("IF_SPARE4", "PE0", "GPIO"), ("IF_SPARE5", "PD7", "GPIO"),
    ("IF_I2C_INT_N", "PE1", "EXTI1"), ("IF_SPARE2", "PD10", "GPIO"), ("IF_SPARE3", "PD14", "GPIO"),
    ("LED_RUN", "PD15", "GPIO"), ("AI5_MODE", "PC1", "GPIO"), ("AI6_MODE", "PC2", "GPIO"), ("AI5_LED", "PC3", "GPIO"),
    ("AI6_LED", "PA8", "GPIO"), ("DI7", "PA0", "GPIO"), ("DI8", "PA1", "GPIO"), ("DI9", "PA2", "GPIO"), ("DI10", "PA3", "GPIO"),
    ("RTC_INT", "PA9", "EXTI9"),
]
H5_BY_NET = {n: (p, f) for n, p, f in H5}
C5_BY_NET = {n: (p, f) for n, p, f in C5}


def mcu_note(nets, conn_pin):
    """Lines 'NET  J-pin -> H5 PIN (FUNC) | C5 PIN (FUNC)' for a block's interface nets."""
    lines = []
    for n in nets:
        h = H5_BY_NET.get(n)
        c = C5_BY_NET.get(n)
        lines.append("%s  ->  card connector pin %s  ->  H5 card: %s (%s)   |   C5 card: %s (%s)" % (
            n, conn_pin.get(n, "-"), h[0] if h else "-", h[1] if h else "-", c[0] if c else "-", c[1] if c else "-"))
    return lines
