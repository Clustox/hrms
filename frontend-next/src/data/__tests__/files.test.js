import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
import { fileToBase64, attachFileToDoc } from "@/data/files"

beforeEach(() => call.mockReset())

function fakeFile(text, name = "note.txt", type = "text/plain") {
	return new File([text], name, { type })
}

describe("files", () => {
	it("fileToBase64 strips the data-url prefix", async () => {
		const b64 = await fileToBase64(fakeFile("hello"))
		// "hello" -> aGVsbG8=  (no "data:...;base64," prefix)
		expect(b64).toBe("aGVsbG8=")
	})

	it("attachFileToDoc uploads base64 content attached to the document", async () => {
		call.mockResolvedValue({ name: "FILE-1" })
		const res = await attachFileToDoc(fakeFile("hello", "medical.txt"), {
			doctype: "Leave Application",
			name: "LV-1",
		})
		expect(call).toHaveBeenCalledWith("hrms.api.upload_base64_file", {
			content: "aGVsbG8=",
			filename: "medical.txt",
			dt: "Leave Application",
			dn: "LV-1",
			fieldname: null,
		})
		expect(res).toEqual({ name: "FILE-1" })
	})
})
