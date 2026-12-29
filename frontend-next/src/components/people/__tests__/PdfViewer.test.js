import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"

// The real worker asset import is irrelevant in jsdom.
vi.mock("pdfjs-dist/build/pdf.worker.min.mjs?url", () => ({ default: "worker.js" }))

const { getDocument, getPage } = vi.hoisted(() => {
	const getPage = vi.fn(() =>
		Promise.resolve({
			getViewport: () => ({ width: 100, height: 150 }),
			render: () => ({ promise: Promise.resolve() }),
		})
	)
	const getDocument = vi.fn(() => ({ promise: Promise.resolve({ numPages: 2, getPage }) }))
	return { getDocument, getPage }
})
vi.mock("pdfjs-dist", () => ({ GlobalWorkerOptions: {}, getDocument }))

import PdfViewer from "@/components/people/PdfViewer.vue"

// Teleport sends the dialog to document.body; stub it so content renders inside the wrapper.
const mountViewer = (props) => mount(PdfViewer, { props, global: { stubs: { teleport: true } } })

beforeEach(() => {
	getDocument.mockClear()
	getPage.mockClear()
	// jsdom has no 2D context; pdf.js only needs an object to render into.
	HTMLCanvasElement.prototype.getContext = vi.fn(() => ({}))
	global.fetch = vi.fn(() => Promise.resolve({ ok: true, arrayBuffer: () => Promise.resolve(new ArrayBuffer(8)) }))
})

describe("PdfViewer", () => {
	it("fetches the document with the session cookie", async () => {
		mountViewer({ url: "/private/files/med.pdf", title: "Medical" })
		await flushPromises()
		expect(global.fetch).toHaveBeenCalledWith("/private/files/med.pdf", { credentials: "include" })
	})

	it("renders one canvas per page", async () => {
		const w = mountViewer({ url: "/private/files/med.pdf", title: "Medical" })
		await flushPromises()
		expect(w.findAll("canvas").length).toBe(2)
	})

	it("exposes no download, print, or open controls", async () => {
		const w = mountViewer({ url: "/private/files/med.pdf", title: "Medical" })
		await flushPromises()
		expect(w.find('[data-testid="download"]').exists()).toBe(false)
		expect(w.find('[data-testid="print"]').exists()).toBe(false)
		expect(w.find("a[href]").exists()).toBe(false)
	})

	it("emits close when the close button is clicked", async () => {
		const w = mountViewer({ url: "/private/files/med.pdf", title: "Medical" })
		await flushPromises()
		await w.find('[data-testid="pdf-close"]').trigger("click")
		expect(w.emitted("close")).toBeTruthy()
	})

	it("shows an error state when the fetch fails", async () => {
		global.fetch = vi.fn(() => Promise.resolve({ ok: false, status: 404 }))
		const w = mountViewer({ url: "/private/files/missing.pdf", title: "Gone" })
		await flushPromises()
		expect(w.find('[data-testid="pdf-error"]').exists()).toBe(true)
		expect(w.findAll("canvas").length).toBe(0)
	})
})
