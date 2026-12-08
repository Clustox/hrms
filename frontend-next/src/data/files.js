// Attach uploads to a document via hrms.api.upload_base64_file, which expects
// base64 content WITHOUT the "data:<mime>;base64," prefix.
import { call } from "@/data/call"

// Read a browser File/Blob into base64, stripped of the data-url prefix.
export function fileToBase64(file) {
	return new Promise((resolve, reject) => {
		const reader = new FileReader()
		reader.onload = () => {
			const result = String(reader.result || "")
			const comma = result.indexOf(",")
			resolve(comma >= 0 ? result.slice(comma + 1) : result)
		}
		reader.onerror = () => reject(reader.error || new Error("Couldn't read the file"))
		reader.readAsDataURL(file)
	})
}

// Attach a File to an existing document. With no fieldname it becomes a general
// (sidebar) attachment — the same thing the old form's attachment view produced.
export async function attachFileToDoc(file, { doctype, name, fieldname = null } = {}) {
	const content = await fileToBase64(file)
	return call("hrms.api.upload_base64_file", {
		content,
		filename: file.name,
		dt: doctype,
		dn: name,
		fieldname,
	})
}
