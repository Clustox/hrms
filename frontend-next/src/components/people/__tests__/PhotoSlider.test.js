import { mount } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest"
import PhotoSlider from "@/components/people/PhotoSlider.vue"

const PHOTOS = [
	{ name: "a", image: "/f/a.jpg", caption: "Eid", event: "Eid 2026" },
	{ name: "b", image: "/f/b.jpg", caption: "Retreat", event: "Retreat" },
	{ name: "c", image: "/f/c.jpg", caption: "Town hall", event: "Town hall" },
]

const activeIndex = (w) => w.findAll('[data-testid="slide"]').findIndex((s) => s.attributes("data-active") === "true")

beforeEach(() => vi.useFakeTimers())
afterEach(() => vi.useRealTimers())

describe("PhotoSlider", () => {
	it("shows the first photo initially with one slide per photo", () => {
		const w = mount(PhotoSlider, { props: { photos: PHOTOS } })
		expect(w.findAll('[data-testid="slide"]').length).toBe(3)
		expect(activeIndex(w)).toBe(0)
	})

	it("advances to the next photo and wraps on next", async () => {
		const w = mount(PhotoSlider, { props: { photos: PHOTOS } })
		await w.find('[data-testid="slider-next"]').trigger("click")
		expect(activeIndex(w)).toBe(1)
		await w.find('[data-testid="slider-next"]').trigger("click")
		await w.find('[data-testid="slider-next"]').trigger("click")
		expect(activeIndex(w)).toBe(0)
	})

	it("wraps backwards on prev", async () => {
		const w = mount(PhotoSlider, { props: { photos: PHOTOS } })
		await w.find('[data-testid="slider-prev"]').trigger("click")
		expect(activeIndex(w)).toBe(2)
	})

	it("auto-advances on a timer with multiple photos", async () => {
		const w = mount(PhotoSlider, { props: { photos: PHOTOS } })
		expect(activeIndex(w)).toBe(0)
		vi.advanceTimersByTime(5000)
		await w.vm.$nextTick()
		expect(activeIndex(w)).toBe(1)
	})

	it("does not auto-advance or show controls with a single photo", async () => {
		const w = mount(PhotoSlider, { props: { photos: [PHOTOS[0]] } })
		expect(w.find('[data-testid="slider-next"]').exists()).toBe(false)
		vi.advanceTimersByTime(20000)
		await w.vm.$nextTick()
		expect(activeIndex(w)).toBe(0)
	})

	it("renders the caption of the active photo", () => {
		const w = mount(PhotoSlider, { props: { photos: PHOTOS } })
		expect(w.find('[data-testid="slider-caption"]').text()).toContain("Eid")
	})
})
